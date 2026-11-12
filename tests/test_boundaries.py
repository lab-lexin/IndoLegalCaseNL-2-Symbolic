from __future__ import annotations

import copy
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from spo_legal.artifacts.layout import stage_file
from spo_legal.models.contracts import (
    Completion,
    CompletionFailure,
)
from spo_legal.models.adapters.gemini.client import (
    Gemini,
    build_request,
)
from spo_legal.models.adapters.gemini.settings import (
    Settings,
    load_settings,
)
from spo_legal.packets import check_manifest, check_packet
from spo_legal.execution.runners.case import execute
from spo_legal.translation.direct.prompts import (
    compile_translator,
)
from spo_legal.packets import (
    translator_input,
)
from spo_legal.reconstruction.prompts import (
    verbalizer_input,
)
from spo_legal.errors import InputError
from spo_legal.representation.schema import parse_json, validate


def representation():
    return {
        "objects": {
            "o_actor": "terdakwa",
            "o_fruit": "buah kelapa",
            "o_element": "unsur mengambil barang sesuatu",
        },
        "statements": [
            {"id": "s_take", "spo": ["o_actor", "mengambil", "o_fruit"]},
            {"id": "s_count", "spo": ["o_fruit", "berjumlah", 8]},
            {"id": "s_conclusion", "spo": ["o_element", "terpenuhi", None]},
            {"id": "s_basis", "spo": ["s_conclusion", "berdasarkan", "g_reasons"]},
        ],
        "groups": [
            {"id": "g_reasons", "operator": "AND", "members": ["s_take", "s_count"]}
        ],
    }


class StructuralChecks(unittest.TestCase):
    def test_dynamic_relations_reified_conclusion_numeric_and_unary(self):
        self.assertTrue(validate(representation())["valid"])

    def test_bad_types_and_unhashable_ids_fail_without_crashing(self):
        mutations = [
            lambda value: value.update(objects=[]),
            lambda value: value["statements"][0].update(id=[]),
            lambda value: value["statements"][0].update(
                spo=[{}, "relation", "o_fruit"]
            ),
            lambda value: value["groups"][0].update(id={}),
            lambda value: value["groups"][0].update(members=[{}]),
            lambda value: value["statements"].append(None),
            lambda value: value["groups"].append(None),
        ]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                value = representation()
                mutate(value)
                self.assertFalse(validate(value)["valid"])

    def test_numeric_bool_and_nonfinite_are_rejected(self):
        for number in (True, False, float("nan"), float("inf"), float("-inf")):
            value = representation()
            value["statements"][1]["spo"][2] = number
            self.assertFalse(validate(value)["valid"])

    def test_duplicate_ids_and_duplicate_json_keys_are_rejected(self):
        for identifier in ("s_take", "o_actor", "g_reasons"):
            value = representation()
            value["statements"].append(
                {"id": identifier, "spo": ["o_actor", "ada", None]}
            )
            self.assertIn(
                "duplicate_id", [item["code"] for item in validate(value)["errors"]]
            )
        with self.assertRaisesRegex(InputError, "duplicate_json_key"):
            parse_json('{"objects":{"x":"one","x":"two"},"statements":[],"groups":[]}')

    def test_missing_references_are_not_repaired(self):
        value = representation()
        value["statements"][0]["spo"][2] = "undeclared"
        before = copy.deepcopy(value)
        self.assertFalse(validate(value)["valid"])
        self.assertEqual(before, value)

    def test_group_members_must_be_statements_or_groups(self):
        value = representation()
        for members in ([], ["o_actor"], ["unknown"], ["s_take", "s_take"]):
            value["groups"][0]["members"] = members
            self.assertFalse(validate(value)["valid"])

    def test_statement_group_and_mixed_cycles_are_rejected(self):
        variants = []
        value = representation()
        value["statements"][0]["spo"][0] = "s_take"
        variants.append(value)
        value = representation()
        value["groups"][0]["members"] = ["g_reasons"]
        variants.append(value)
        value = representation()
        value["groups"][0]["members"].append("s_basis")
        variants.append(value)
        for value in variants:
            self.assertIn(
                "cyclic_statement_or_group_reference",
                [item["code"] for item in validate(value)["errors"]],
            )

    def test_acyclic_shared_dependencies_are_valid(self):
        value = representation()
        value["groups"].append(
            {"id": "g_more", "operator": "OR", "members": ["g_reasons", "s_take"]}
        )
        self.assertTrue(validate(value)["valid"])


class InformationBoundaries(unittest.TestCase):
    def test_translator_receives_explicit_conclusion_and_marked_context_only(self):
        conclusion = "menimbang bahwa unsur ke 2 telah terpenuhi"
        packet = {
            "passages": [{"id": "p1", "text": conclusion, "review": "SECRET_REVIEW"}],
            "context": [
                {
                    "id": "c1",
                    "text": "rujukan yang dinyatakan",
                    "metadata": "SECRET_CONTEXT_METADATA",
                }
            ],
            "source": "SECRET_SOURCE_PATH",
            "court_outcome": "SECRET_OUTCOME",
            "manual_example": "SECRET_EXAMPLE",
            "reviewed_representation": {
                "objects": {"o_reference": "SECRET_REVIEWED_ANSWER"},
                "sections": [],
            },
            "reference_manifest": {"path": "SECRET_REFERENCE_PATH"},
        }
        selected = translator_input(packet)
        self.assertEqual(set(selected), {"passages", "context"})
        for style in ("zero-shot", "few-shot"):
            with self.subTest(style=style):
                prompt = compile_translator(packet, style=style).readable()
                self.assertIn(conclusion, prompt)
                self.assertIn("rujukan yang dinyatakan", prompt)
                self.assertNotIn("SECRET_", prompt)

    def test_extra_source_fields_are_rejected_before_verbalization(self):
        for at_top in (True, False):
            value = representation()
            if at_top:
                value["source_text"] = "SOURCE_ONLY"
            else:
                value["statements"][0]["quote"] = "SOURCE_ONLY"
            with self.assertRaisesRegex(InputError, "invalid_representation"):
                verbalizer_input(value)

    def test_core_is_a_copy_and_contains_no_packet(self):
        value = representation()
        core = verbalizer_input(value)
        core["objects"]["o_actor"] = "changed"
        self.assertEqual(value["objects"]["o_actor"], "terdakwa")

    def test_fixture_pipeline_preserves_boundaries_and_labels_demo(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            packet = root / "packet.json"
            packet.write_text(
                json.dumps(
                    {
                        "passages": [{"id": "p1", "text": "SOURCE_ONLY"}],
                        "source": {"path": "SOURCE_PATH_ONLY"},
                        "context": [],
                        "manual_example": "EXAMPLE_ONLY",
                    }
                ),
                encoding="utf-8",
            )
            fixture = root / "fixture.json"
            fixture.write_text(json.dumps(representation()), encoding="utf-8")
            with patch("spo_legal.models.adapters.gemini.runtime.Gemini") as client:
                result = execute(
                    provider="fixture",
                    output_dir=root / "runs",
                    packet_file=packet,
                    representation_file=fixture,
                    env_file=root / "nonexistent.env",
                )
                client.assert_not_called()
            self.assertEqual(result.status, "completed_fixture")
            run = json.loads(
                (result.output_dir / "run.json").read_text(encoding="utf-8")
            )
            self.assertFalse(run["model_translation"])
            self.assertFalse(run["semantic_fidelity_assessed"])
            for stage in ("translator", "verbalizer"):
                saved_prompt = (
                    result.output_dir / stage_file(stage, "prompt.txt")
                ).read_bytes()
                self.assertEqual(
                    run["prompts"][stage]["sha256"],
                    hashlib.sha256(saved_prompt).hexdigest(),
                )
                self.assertIsNone(run["prompts"][stage]["generation_config"])
            source_free = (result.output_dir / "04_verbalization/prompt.txt").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("SOURCE_ONLY", source_free)
            self.assertNotIn("SOURCE_PATH_ONLY", source_free)
            self.assertNotIn("EXAMPLE_ONLY", source_free)
            self.assertIn(
                "OFFLINE FIXTURE",
                (result.output_dir / "05_final/reconstruction.txt").read_text(
                    encoding="utf-8"
                ),
            )
            self.assertEqual(
                json.loads(
                    (result.output_dir / "04_verbalization/input.json").read_text(
                        encoding="utf-8"
                    )
                ),
                representation(),
            )

    def test_invalid_model_output_without_correction_is_saved_and_verbalizer_never_called(
        self,
    ):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            packet = root / "packet.json"
            packet.write_text(
                json.dumps({"passages": [{"id": "p1", "text": "unsur terpenuhi"}]}),
                encoding="utf-8",
            )
            invalid = representation()
            invalid["statements"][0]["spo"][2] = "missing"
            raw = json.dumps(invalid)
            with (
                patch(
                    "spo_legal.models.adapters.gemini.runtime.load_settings",
                    return_value=Settings(("PRIVATE_KEY",), "model-t", "model-v"),
                ),
                patch("spo_legal.models.adapters.gemini.runtime.Gemini") as provider,
            ):
                provider.return_value.complete.return_value = Completion(
                    raw, {"requested_model": "model-t"}
                )
                result = execute(
                    provider="gemini",
                    output_dir=root / "runs",
                    packet_file=packet,
                    reference_corrections=0,
                )
                self.assertEqual(provider.return_value.complete.call_count, 1)
            self.assertEqual(result.exit_code, 2)
            self.assertEqual(
                (result.output_dir / "02_translation/response.txt").read_text(
                    encoding="utf-8"
                ),
                raw,
            )
            self.assertTrue(
                (result.output_dir / "02_translation/validation.json").exists()
            )
            self.assertFalse(
                (result.output_dir / "04_verbalization/input.json").exists()
            )
            self.assertFalse(
                (result.output_dir / "05_final/reconstruction.txt").exists()
            )

    def test_verbalize_only_runs_no_translator_and_preserves_prompt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fixture = root / "manual.json"
            fixture.write_text(json.dumps(representation()), encoding="utf-8")
            with (
                patch(
                    "spo_legal.models.adapters.gemini.runtime.load_settings",
                    return_value=Settings(("PRIVATE_KEY",), None, "model-v"),
                ),
                patch("spo_legal.models.adapters.gemini.runtime.Gemini") as provider,
            ):
                provider.return_value.complete.return_value = Completion(
                    "Rekonstruksi.", {"requested_model": "model-v"}
                )
                result = execute(
                    provider="gemini",
                    output_dir=root / "runs",
                    representation_file=fixture,
                    verbalize_only=True,
                    request_timeout=120,
                )
                provider.return_value.complete.assert_called_once()
                self.assertEqual(provider.call_args.kwargs["timeout"], 120)
            self.assertEqual(result.status, "completed")
            self.assertFalse((result.output_dir / "02_translation/prompt.txt").exists())
            self.assertEqual(
                (result.output_dir / "05_final/reconstruction.txt").read_text(
                    encoding="utf-8"
                ),
                "Rekonstruksi.",
            )
            run = json.loads(
                (result.output_dir / "run.json").read_text(encoding="utf-8")
            )
            self.assertEqual(run["provider_settings"]["request_timeout_seconds"], 120)
            saved_prompt = (
                result.output_dir / "04_verbalization/prompt.txt"
            ).read_bytes()
            self.assertEqual(
                run["prompts"]["verbalizer"]["sha256"],
                hashlib.sha256(saved_prompt).hexdigest(),
            )


class ProviderBoundaries(unittest.TestCase):
    def test_http_and_transport_errors_never_expose_secret_or_body(self):
        secret = "SECRET_API_KEY_VALUE"
        client = Gemini(Settings((secret,), "model-t", "model-v"), max_attempts=1)
        errors = [
            HTTPError(
                "https://example.invalid/?key=" + secret,
                400,
                secret,
                {"header": secret},
                io.BytesIO(secret.encode()),
            ),
            URLError(secret),
            ValueError("Invalid header value: " + secret),
        ]
        for error in errors:
            with patch("spo_legal.models.adapters.gemini.client.urlopen", side_effect=error):
                with self.assertRaises(CompletionFailure) as raised:
                    client.complete(
                        build_request("instructions", "test", output_mode="text"),
                        "model-t",
                    )
            self.assertNotIn(secret, str(raised.exception))
            self.assertNotIn(secret, json.dumps(raised.exception.diagnostic()))
        self.assertNotIn(secret, repr(client.settings))

    def test_retry_is_bounded_and_model_is_never_switched(self):
        client = Gemini(Settings(("KEY_A", "KEY_B"), "model-t", "model-v"), timeout=40)
        with (
            patch(
                "spo_legal.models.adapters.gemini.client.urlopen", side_effect=URLError("private")
            ) as opened,
            patch("spo_legal.models.adapters.gemini.client.time.sleep"),
        ):
            with self.assertRaises(CompletionFailure):
                client.complete(
                    build_request("instructions", "test", output_mode="json"), "model-t"
                )
        self.assertEqual(opened.call_count, 2)
        for call in opened.call_args_list:
            request = call.args[0]
            self.assertEqual(
                request.full_url,
                "https://generativelanguage.googleapis.com/v1beta/models/model-t:generateContent",
            )
            self.assertEqual(call.kwargs["timeout"], 40)
            self.assertEqual(
                json.loads(request.data)["generationConfig"]["responseMimeType"],
                "application/json",
            )
        with self.assertRaises(InputError):
            Gemini(client.settings, max_attempts=3)
        with self.assertRaises(InputError):
            Gemini(client.settings, timeout=121)

    def test_custom_timeout_reaches_transport_and_upper_bound_is_enforced(self):
        settings = Settings(("PRIVATE",))
        for timeout in (90, 120):
            with self.subTest(timeout=timeout):
                client = Gemini(settings, timeout=timeout, max_attempts=1)
                with patch(
                    "spo_legal.models.adapters.gemini.client.urlopen", side_effect=TimeoutError()
                ) as opened:
                    with self.assertRaises(CompletionFailure) as raised:
                        client.complete(
                            build_request("instructions", "test", output_mode="text"),
                            "requested-model",
                        )
                self.assertEqual(opened.call_args.kwargs["timeout"], timeout)
                self.assertEqual(
                    raised.exception.diagnostic()["completion_metadata"][
                        "request_timeout_seconds"
                    ],
                    timeout,
                )
        for invalid in (0, -1, 120.001, float("inf"), float("nan"), True):
            with (
                self.subTest(invalid_timeout=invalid),
                patch("spo_legal.models.adapters.gemini.client.urlopen") as opened,
            ):
                with self.assertRaisesRegex(InputError, "invalid_timeout"):
                    Gemini(settings, timeout=invalid)
                opened.assert_not_called()

    def test_success_records_requested_and_returned_model_and_usage(self):
        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps(
                    {
                        "candidates": [
                            {
                                "content": {
                                    "parts": [
                                        {"text": "hidden", "thought": True},
                                        {"text": "visible"},
                                    ]
                                },
                                "finishReason": "STOP",
                            }
                        ],
                        "modelVersion": "returned-version",
                        "usageMetadata": {
                            "promptTokenCount": 2,
                            "candidatesTokenCount": 3,
                        },
                    }
                ).encode()

        with patch("spo_legal.models.adapters.gemini.client.urlopen", return_value=Response()) as opened:
            completion = Gemini(Settings(("PRIVATE",))).complete(
                build_request("instructions", "test", output_mode="text"),
                "requested-model",
            )
        self.assertEqual(completion.text, "visible")
        self.assertEqual(completion.metadata["requested_model"], "requested-model")
        self.assertEqual(
            completion.metadata["returned_model_version"], "returned-version"
        )
        self.assertEqual(completion.metadata["usage"]["promptTokenCount"], 2)
        sent_config = json.loads(opened.call_args.args[0].data)["generationConfig"]
        self.assertEqual(completion.metadata["generation_config"], sent_config)
        self.assertEqual(opened.call_args.kwargs["timeout"], 90)

    def test_settings_require_explicit_file_and_obey_stage_and_process_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            env = Path(temp) / ".env"
            env.write_text(
                "GEMINI_API_KEYS=FILE_A,FILE_B\nNL2LEGAL_MODEL=fallback\nSPO_TRANSLATOR_MODEL=file-translator\n",
                encoding="utf-8",
            )
            settings = load_settings(
                env,
                verbalizer_model="cli-verbalizer",
                environ={
                    "GEMINI_API_KEY": "PROCESS_KEY",
                    "SPO_TRANSLATOR_MODEL": "process-translator",
                },
            )
            self.assertEqual(settings.api_keys, ("PROCESS_KEY",))
            self.assertEqual(settings.translator_model, "process-translator")
            self.assertEqual(settings.verbalizer_model, "cli-verbalizer")
            with self.assertRaisesRegex(InputError, "missing_api_key"):
                load_settings(environ={})
            with self.assertRaisesRegex(InputError, "invalid_model_name"):
                load_settings(env, translator_model="bad/model", environ={})


class PacketProvenance(unittest.TestCase):
    def test_hash_and_exact_unicode_half_open_slice_without_normalization(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            raw = "header\r\nsebelum é😀 unsur terpenuhi sesudah\r\n".encode("utf-8")
            (root / "source.xml").write_bytes(raw)
            line = raw.decode().splitlines()[1]
            start = line.index("é")
            end = line.index(" sesudah")
            packet = {
                "packet_id": "p",
                "source": {
                    "path": "source.xml",
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "representation": "normalized_xml",
                    "original_pdf_verified": False,
                },
                "passages": [
                    {
                        "id": "p2",
                        "text": line[start:end],
                        "line": 2,
                        "column_start": start,
                        "column_end": end,
                    }
                ],
                "context": [],
            }
            self.assertTrue(check_packet(packet, root)["valid"])
            packet["passages"][0]["text"] += " "
            self.assertFalse(check_packet(packet, root)["valid"])
            packet["passages"][0]["text"] = line[start:end]
            (root / "source.xml").write_bytes(raw + b" ")
            self.assertIn(
                "source_hash_mismatch",
                [error["code"] for error in check_packet(packet, root)["errors"]],
            )

    def test_manifest_metadata_mismatch_fails_even_when_source_slice_matches(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            raw = b"unsur terpenuhi\n"
            (root / "source.xml").write_bytes(raw)
            digest = hashlib.sha256(raw).hexdigest()
            packet = {
                "packet_id": "p",
                "case_id": "case-a",
                "source": {"path": "source.xml", "sha256": digest},
                "passages": [
                    {
                        "id": "p1",
                        "text": "unsur terpenuhi",
                        "line": 1,
                        "column_start": 0,
                        "column_end": 15,
                    }
                ],
                "selection": {"start_line": 1, "end_line": 1},
            }
            (root / "packet.json").write_text(json.dumps(packet), encoding="utf-8")
            manifest = {
                "entries": [
                    {
                        "packet_id": "p",
                        "case_id": "case-b",
                        "source_path": "source.xml",
                        "source_sha256": digest,
                        "start_line": 1,
                        "end_line": 1,
                        "packet_path": "packet.json",
                    }
                ]
            }
            report = check_manifest(manifest, root)
            self.assertFalse(report["valid"])
            self.assertIn(
                "manifest_packet_mismatch",
                [error["code"] for error in report["packets"][0]["errors"]],
            )


if __name__ == "__main__":
    unittest.main()
