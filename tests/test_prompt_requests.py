"""Exercise actual role/config bodies, input isolation, and installed resources offline."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from spo_legal.__main__ import main
from spo_legal.artifacts.layout import stage_file
from spo_legal.models.contracts import (
    CompletionFailure,
)
from spo_legal.models.adapters.gemini.client import (
    Gemini,
    build_request,
)
from spo_legal.models.adapters.gemini.settings import (
    Settings,
)
from spo_legal.execution.runners.case import execute
from spo_legal.translation.direct.prompts import (
    compile_translator,
    load_examples,
)
from spo_legal.reconstruction.prompts import (
    compile_verbalizer,
)
from spo_legal.errors import InputError
from spo_legal.representation.schema import validate


def minimal_core():
    return {
        "objects": {"o": "unsur X"},
        "sections": [
            {
                "id": "section_x",
                "heading": "Unsur X",
                "statements": [{"id": "s", "spo": ["o", "terpenuhi", None]}],
                "groups": [],
            }
        ],
    }


class FakeResponse:
    status = 200

    def __init__(self, output):
        self.output = output

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(
            {
                "candidates": [
                    {
                        "content": {"parts": [{"text": self.output}]},
                        "finishReason": "STOP",
                    }
                ],
                "modelVersion": "fake-version",
            }
        ).encode()


class PromptBoundaries(unittest.TestCase):
    def test_fixed_examples_are_valid_and_only_few_shot_compiles_them(self):
        examples, file_hash, hashes = load_examples()
        self.assertEqual(len(examples), 4)
        for example in examples:
            self.assertTrue(validate(example["output"])["valid"])
            self.assertEqual(len(hashes[example["id"]]), 64)
        packet = {
            "passages": [{"id": "target", "text": "TARGET_ONLY"}],
            "analyses": [{"id": "a1", "articles": [], "charge": None,
                          "passage_ids": ["target"], "elements": []}],
        }
        few = compile_translator(packet)
        zero = compile_translator(packet, style="zero-shot")
        self.assertEqual(few.example_ids, tuple(example["id"] for example in examples))
        self.assertEqual(few.examples_sha256, file_hash)
        self.assertEqual(zero.example_ids, ())
        self.assertIsNone(zero.examples_sha256)
        for example in examples:
            text = example["input"]["sections"][0]["passages"][0]["text"]
            self.assertIn(text, few.user_payload)
            self.assertNotIn(text, zero.user_payload)
        self.assertIn("TARGET_ONLY", zero.user_payload)
        self.assertNotIn("TARGET_ONLY", few.instructions)

    def test_bad_fixed_examples_fail_instead_of_being_repaired(self):
        examples, _, _ = load_examples()
        pair = {key: copy.deepcopy(examples[0][key]) for key in ("id", "input", "output")}
        malformed = [{"principle": examples[0]["principle"],
                      "guidance": examples[0]["guidance"], "examples": [pair]}]
        pair["output"]["sections"][0]["statements"][0]["spo"][2] = "missing"
        with patch(
            "spo_legal.prompts.examples.read_resource",
            return_value=json.dumps(malformed).encode(),
        ):
            with self.assertRaisesRegex(InputError, "invalid_representation"):
                load_examples()
        pair = {key: examples[0][key] for key in ("id", "input", "output")}
        malformed[0]["examples"] = [pair, pair]
        with patch(
            "spo_legal.prompts.examples.read_resource",
            return_value=json.dumps(malformed).encode(),
        ):
            with self.assertRaisesRegex(InputError, "duplicate_example_id"):
                load_examples()

    def test_verbalizer_payload_is_core_only_with_no_synthetic_examples(self):
        core = minimal_core()
        prompt = compile_verbalizer(core)
        payload = json.loads(
            prompt.user_payload.split("```json\n", 1)[1].split("\n```", 1)[0]
        )
        self.assertEqual(payload, core)
        self.assertEqual(prompt.example_ids, ())
        self.assertIsNone(prompt.examples_sha256)
        malicious = {**core, "source_text": "SOURCE_SECRET"}
        with self.assertRaises(InputError):
            compile_verbalizer(malicious)


class RequestBodies(unittest.TestCase):
    def test_roles_and_schema_config_express_the_core_contract(self):
        request = build_request("SYSTEM_ONLY", "SOURCE_ONLY", output_mode="schema")
        self.assertEqual(
            request["systemInstruction"], {"parts": [{"text": "SYSTEM_ONLY"}]}
        )
        self.assertEqual(
            request["contents"], [{"role": "user", "parts": [{"text": "SOURCE_ONLY"}]}]
        )
        config = request["generationConfig"]
        self.assertEqual(config["temperature"], 1.0)
        self.assertNotIn("responseMimeType", config)
        self.assertEqual(
            config["responseFormat"]["text"]["mimeType"], "APPLICATION_JSON"
        )
        schema = config["responseFormat"]["text"]["schema"]
        self.assertEqual(set(schema["required"]), {"objects", "statements", "groups"})
        self.assertIs(schema["additionalProperties"], False)
        self.assertEqual(
            schema["properties"]["objects"]["additionalProperties"], {"type": "string"}
        )
        statement = schema["properties"]["statements"]["items"]
        self.assertIs(statement["additionalProperties"], False)
        triple = statement["properties"]["spo"]
        self.assertEqual((triple["minItems"], triple["maxItems"]), (3, 3))
        self.assertEqual(
            triple["prefixItems"][:2], [{"type": "string"}, {"type": "string"}]
        )
        self.assertEqual(
            triple["prefixItems"][2]["anyOf"],
            [{"type": "string"}, {"type": "number"}, {"type": "null"}],
        )
        group = schema["properties"]["groups"]["items"]
        self.assertIs(group["additionalProperties"], False)
        self.assertEqual(group["properties"]["operator"]["enum"], ["AND", "OR"])
        self.assertEqual(group["properties"]["members"]["minItems"], 1)

    def test_legacy_json_is_explicit_and_schema_http_error_has_no_fallback(self):
        legacy = build_request("system", "source", output_mode="json")
        self.assertEqual(
            legacy["generationConfig"]["responseMimeType"], "application/json"
        )
        self.assertNotIn("responseFormat", legacy["generationConfig"])
        text = build_request("system", "core", output_mode="text")
        self.assertNotIn("responseMimeType", text["generationConfig"])
        self.assertNotIn("responseFormat", text["generationConfig"])
        error = HTTPError(
            "https://example.invalid", 400, "private", {}, io.BytesIO(b"private")
        )
        with patch("spo_legal.models.adapters.gemini.client.urlopen", side_effect=error) as opened:
            with self.assertRaises(CompletionFailure):
                Gemini(Settings(("PRIVATE_KEY",))).complete(
                    build_request("system", "source", output_mode="schema"),
                    "fake-model",
                )
        self.assertEqual(opened.call_count, 1)
        self.assertIn(
            "responseFormat",
            json.loads(opened.call_args.args[0].data)["generationConfig"],
        )

    def test_executed_bodies_match_saved_bytes_and_hashes_for_both_stages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            packet = root / "packet.json"
            packet.write_text(
                json.dumps(
                    {
                        "passages": [{"id": "p", "text": "SOURCE_ONLY"}],
                        "court_outcome": "METADATA_ONLY",
                        "context": [],
                    }
                ),
                encoding="utf-8",
            )
            responses = [
                FakeResponse(json.dumps(minimal_core())),
                FakeResponse("Rekonstruksi."),
            ]
            settings = Settings(("PRIVATE_KEY",), "fake-translator", "fake-verbalizer")
            with (
                patch("spo_legal.models.adapters.gemini.runtime.load_settings", return_value=settings),
                patch("spo_legal.models.adapters.gemini.client.urlopen", side_effect=responses) as opened,
            ):
                result = execute(
                    provider="gemini",
                    output_dir=root / "runs",
                    packet_file=packet,
                    temperature=0.0,
                )
            self.assertEqual(result.status, "completed")
            self.assertEqual(opened.call_count, 2)
            metadata = json.loads(
                (result.output_dir / "run.json").read_text(encoding="utf-8")
            )
            for index, stage in enumerate(("translator", "verbalizer")):
                saved = (
                    result.output_dir / stage_file(stage, "request.json")
                ).read_bytes()
                self.assertEqual(saved, opened.call_args_list[index].args[0].data)
                self.assertNotIn(b"PRIVATE_KEY", saved)
                request = json.loads(saved)
                self.assertEqual(request["generationConfig"]["temperature"], 0.0)
                prompt = metadata["prompts"][stage]
                self.assertEqual(
                    prompt["request_sha256"], hashlib.sha256(saved).hexdigest()
                )
                self.assertEqual(
                    prompt["generation_config"], request["generationConfig"]
                )
                self.assertEqual(
                    metadata["stages"][stage]["generation_config"],
                    request["generationConfig"],
                )
                for name in ("system", "user"):
                    role_bytes = (
                        result.output_dir / stage_file(stage, f"{name}.txt")
                    ).read_bytes()
                    self.assertEqual(
                        prompt[f"{name}_sha256"], hashlib.sha256(role_bytes).hexdigest()
                    )
            verbalizer_request = opened.call_args_list[1].args[0].data.decode()
            self.assertNotIn("SOURCE_ONLY", verbalizer_request)
            self.assertNotIn("METADATA_ONLY", verbalizer_request)
            self.assertNotIn("# Synthetic demonstrations", verbalizer_request)
            self.assertEqual(metadata["prompts"]["verbalizer"]["example_ids"], [])

    def test_cli_defaults_and_explicit_options_reach_the_pipeline(self):
        result = type(
            "Result",
            (),
            {
                "status": "completed_fixture",
                "output_dir": Path("example-run"),
                "exit_code": 0,
            },
        )()
        base = [
            "run",
            "--packet",
            "packet.json",
            "--provider",
            "fixture",
            "--representation",
            "core.json",
        ]
        for extra, style, mode in (
            ([], "few-shot", "schema"),
            (
                ["--prompt-style", "zero-shot", "--output-mode", "json"],
                "zero-shot",
                "json",
            ),
        ):
            with (
                patch(
                    "spo_legal.__main__.execute", return_value=result
                ) as execute_mock,
                patch("sys.stdout", new=io.StringIO()),
            ):
                self.assertEqual(main(base + extra), 0)
            self.assertEqual(execute_mock.call_args.kwargs["prompt_style"], style)
            self.assertEqual(execute_mock.call_args.kwargs["output_mode"], mode)
            self.assertEqual(execute_mock.call_args.kwargs["temperature"], 1.0)
            self.assertEqual(execute_mock.call_args.kwargs["reference_corrections"], 2)
        with (
            patch("spo_legal.__main__.execute", return_value=result) as execute_mock,
            patch("sys.stdout", new=io.StringIO()),
        ):
            self.assertEqual(main(base + ["--temperature", "0"]), 0)
        self.assertEqual(execute_mock.call_args.kwargs["temperature"], 0.0)
        with (
            patch("spo_legal.__main__.execute", return_value=result) as execute_mock,
            patch("sys.stdout", new=io.StringIO()),
        ):
            self.assertEqual(main(base + ["--reference-corrections", "0"]), 0)
        self.assertEqual(execute_mock.call_args.kwargs["reference_corrections"], 0)
        with self.assertRaisesRegex(InputError, "invalid_output_mode"):
            execute(
                provider="fixture",
                output_dir=Path("unused"),
                output_mode="automatic-fallback",
            )

    def test_invalid_temperature_fails_before_creating_run_or_request(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "runs"
            for value in (-0.1, 2.1, float("nan"), float("inf"), True, "0.2"):
                with self.subTest(value=value):
                    with self.assertRaisesRegex(InputError, "invalid_temperature"):
                        execute(
                            provider="fixture", output_dir=output, temperature=value
                        )
                    with self.assertRaisesRegex(InputError, "invalid_temperature"):
                        build_request(
                            "system", "source", output_mode="schema", temperature=value
                        )
            self.assertFalse(output.exists())


class PackageResources(unittest.TestCase):
    def test_resources_load_from_zip_outside_checkout(self):
        """Exercise importlib.resources without optional package-build dependencies."""
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=source) as temp:
            root = Path(temp)
            package = root / "spo_legal.zip"
            with zipfile.ZipFile(package, "w") as archive:
                for path in (source / "spo_legal").rglob("*"):
                    if path.is_file() and "__pycache__" not in path.parts:
                        archive.write(path, path.relative_to(source).as_posix())
            self.assert_resource_import(package, root)

    def assert_resource_import(self, package, root):
        script = "\n".join(
            (
                "import json",
                "from spo_legal.translation.direct.prompts import compile_translator",
                "from spo_legal.reconstruction.prompts import compile_verbalizer",
                "from spo_legal.correction.prompts import compile_reference_correction",
                "packet = {'passages': [{'id': 'p', 'text': 'test'}], 'analyses': "
                "[{'id': 'a1', 'articles': [], 'charge': None, 'passage_ids': ['p'], 'elements': []}]}",
                "core = {'objects': {}, 'statements': [], 'groups': []}",
                "p = compile_translator(packet)",
                "v = compile_verbalizer(core)",
                "c = compile_reference_correction(packet, json.dumps(core), {'errors': []})",
                "print(p.version, v.version, len(p.example_ids), c.version)",
            )
        )
        smoke = subprocess.run(
            ["rtk", "proxy", sys.executable, "-X", "utf8", "-c", script],
            cwd=root,
            env={**os.environ, "PYTHONPATH": str(package)},
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(smoke.returncode, 0, smoke.stdout + smoke.stderr)
        self.assertEqual(smoke.stdout.strip(), "0.12 0.11 4 0.8")

    @unittest.skipUnless(
        importlib.util.find_spec("setuptools")
        and importlib.util.find_spec("pip")
        and importlib.util.find_spec("wheel")
        and shutil.which("rtk"),
        "wheel build needs local pip/setuptools/wheel and RTK; ZIP resource import is checked separately",
    )
    def test_wheel_contains_and_loads_resources_outside_checkout(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=source) as temp:
            root = Path(temp)
            project = root / "project"
            project.mkdir()
            shutil.copy2(source / "pyproject.toml", project)
            shutil.copytree(
                source / "spo_legal",
                project / "spo_legal",
                ignore=shutil.ignore_patterns("__pycache__"),
            )
            wheels = root / "wheels"
            build = subprocess.run(
                [
                    "rtk",
                    "proxy",
                    sys.executable,
                    "-m",
                    "pip",
                    "wheel",
                    "--no-build-isolation",
                    "--no-deps",
                    "--no-index",
                    str(project),
                    "--wheel-dir",
                    str(wheels),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
            (wheel,) = wheels.glob("*.whl")
            with zipfile.ZipFile(wheel) as archive:
                for resource_path in (
                    "spo_legal/translation/direct/prompt_templates/instructions.md",
                    "spo_legal/translation/direct/prompt_templates/response_trees.md",
                    "spo_legal/translation/direct/prompt_templates/response_sr.md",
                    "spo_legal/reconstruction/prompt_templates/verbalizer.md",
                    "spo_legal/correction/prompt_templates/reference_correction.md",
                    "spo_legal/translation/direct/prompt_templates/examples_sr.json",
                    "spo_legal/translation/direct/prompt_templates/examples_trees.json",
                ):
                    self.assertIn(resource_path, archive.namelist())
            self.assert_resource_import(wheel, root)


if __name__ == "__main__":
    unittest.main()
