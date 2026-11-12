"""Verify nested references, restricted repair, and section-preserving run boundaries."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from spo_legal.models.contracts import (
    Completion,
)
from spo_legal.models.adapters.gemini.settings import (
    Settings,
)
from spo_legal.models.adapters.gemini.client import (
    build_request,
)
from spo_legal.correction.procedure import (
    correction_preservation,
    reference_only,
)
from spo_legal.execution.runners.case import execute
from spo_legal.artifacts.recorder import write_json
from spo_legal.correction.prompts import (
    compile_reference_correction,
)
from spo_legal.translation.direct.prompts import (
    compile_translator,
    load_examples,
)
from spo_legal.reconstruction.prompts import (
    compile_verbalizer,
    verbalizer_input,
)
from spo_legal.errors import InputError
from spo_legal.representation.schema import (
    core_records,
    provider_schema,
    read_json,
    validate,
)

PROJECT = Path(__file__).resolve().parents[1]


def section_core():
    return read_json(PROJECT / "deprecated/data/examples/synthetic_sections.representation.json")


def missing_shelf():
    core = section_core()
    del core["objects"]["o_shelf"]
    return core


def legacy_core():
    core = section_core()
    return {
        "objects": core["objects"],
        "statements": core_records(core, "statements"),
        "groups": core_records(core, "groups"),
    }


class SectionStructure(unittest.TestCase):
    def test_shared_objects_and_cross_section_groups_are_valid(self):
        report = validate(section_core())
        self.assertTrue(report["valid"], report)
        self.assertEqual(report["schema_version"], "0.2")
        self.assertEqual(
            report["counts"],
            {"objects": 5, "statements": 6, "groups": 1, "sections": 2},
        )
        self.assertFalse(report["meaning_assessed"])
        self.assertEqual(validate(legacy_core())["schema_version"], "0.1")

    def test_references_resolve_across_sections_in_either_direction(self):
        core = section_core()
        core["sections"][0]["statements"].append(
            {"id": "s7", "spo": ["s4", "dinyatakan_oleh", "o_court"]}
        )
        self.assertTrue(validate(core)["valid"])

    def test_dangling_reference_feedback_identifies_the_nested_record(self):
        report = validate(missing_shelf())
        self.assertTrue(reference_only(report))
        self.assertEqual(
            report["errors"],
            [
                {
                    "path": "$.sections[0].statements[1].spo[2]",
                    "code": "undeclared_reference",
                    "record_id": "s2",
                    "reference": "o_shelf",
                    "expected": "declared_id",
                }
            ],
        )

    def test_invalid_section_structure_cannot_pass_or_enter_verbalization(self):
        changes = (
            ("empty", lambda core: core.update(sections=[]), "expected_nonempty_array"),
            (
                "heading",
                lambda core: core["sections"][0].update(heading=" "),
                "expected_nonempty_heading",
            ),
            (
                "duplicate section",
                lambda core: core["sections"][1].update(id="section_a"),
                "duplicate_section_id",
            ),
            (
                "extra source",
                lambda core: core["sections"][0].update(source_text="SOURCE_ONLY"),
                "expected_exact_section_fields",
            ),
            (
                "mixed formats",
                lambda core: core.update(statements=[]),
                "expected_exact_core_fields",
            ),
            (
                "wrong array",
                lambda core: core["sections"][0].update(groups={}),
                "expected_array",
            ),
            (
                "nonobject section",
                lambda core: core["sections"].append(None),
                "expected_object",
            ),
        )
        for name, change, code in changes:
            with self.subTest(name=name):
                core = section_core()
                change(core)
                report = validate(core)
                self.assertFalse(report["valid"])
                self.assertIn(code, [error["code"] for error in report["errors"]])
                with self.assertRaisesRegex(InputError, "invalid_representation"):
                    verbalizer_input(core)

    def test_global_ids_group_members_and_cross_section_cycles(self):
        for problem in ("duplicate", "object member", "cycle", "section reference"):
            with self.subTest(problem=problem):
                core = section_core()
                if problem == "duplicate":
                    core["sections"][1]["statements"][0]["id"] = "s1"
                    expected = "duplicate_id"
                elif problem == "object member":
                    core["sections"][1]["groups"][0]["members"] = ["o_box"]
                    expected = "expected_statement_or_group_reference"
                elif problem == "cycle":
                    core["sections"][0]["statements"][0]["spo"][0] = "s6"
                    expected = "cyclic_statement_or_group_reference"
                else:
                    core["sections"][1]["statements"][0]["spo"][0] = "section_a"
                    expected = "undeclared_reference"
                self.assertIn(
                    expected, [error["code"] for error in validate(core)["errors"]]
                )

    def test_active_translator_and_examples_use_the_section_schema(self):
        request = build_request(
            "instructions", "input", output_mode="schema", schema_version="0.2"
        )
        schema = request["generationConfig"]["responseFormat"]["text"]["schema"]
        self.assertEqual(schema["required"], ["objects", "sections"])
        sections = schema["properties"]["sections"]
        self.assertEqual(sections["minItems"], 1)
        self.assertEqual(
            sections["items"]["required"], ["id", "heading", "statements", "groups"]
        )
        self.assertFalse(sections["items"]["additionalProperties"])
        self.assertEqual(
            provider_schema()["required"], ["objects", "statements", "groups"]
        )
        prompt = compile_translator({
            "passages": [{"id": "p1", "text": "TARGET_ONLY"}],
            "analyses": [{"id": "a1", "articles": [], "charge": None,
                          "passage_ids": ["p1"], "elements": []}],
        })
        self.assertEqual(prompt.schema_version, "0.2")
        self.assertEqual(prompt.version, "0.12")
        self.assertTrue(
            all(
                validate(item["output"])["schema_version"] == "0.2"
                for item in load_examples()[0]
            )
        )
        with self.assertRaisesRegex(InputError, "unsupported_schema_version"):
            provider_schema("9")
        self.assertFalse(validate(legacy_core(), expected_version="0.2")["valid"])


class SectionRepair(unittest.TestCase):
    def test_legacy_repair_is_independent_of_the_active_translation_contract(self):
        original = legacy_core()
        del original["objects"]["o_shelf"]
        prompt = compile_reference_correction(
            {"passages": [{"id": "p1", "text": "SOURCE_ONLY"}]},
            json.dumps(original),
            validate(original),
        )
        current = compile_translator(
            {"passages": [{"id": "p1", "text": "SOURCE_ONLY"}]},
            style="zero-shot",
        )
        self.assertEqual(prompt.schema_version, "0.1")
        self.assertEqual(prompt.version, "0.7")
        self.assertNotIn(current.instructions, prompt.instructions)
        self.assertIn("Return one JSON edit object", prompt.instructions)
        self.assertIn("actual JSON `null` as `section_id`", prompt.instructions)
        self.assertEqual(prompt.response_contract, "reference_edits_v1")
        self.assertIn('"schema_version": "0.1"', prompt.user_payload)
        self.assertIn("$.statements[1].spo[2]", prompt.user_payload)

    def test_correction_inventory_preserves_global_and_section_information(self):
        original = missing_shelf()
        report = validate(original)
        prompt = compile_reference_correction(
            {
                "passages": [{"id": "p1", "text": "SOURCE_ONLY"}],
                "manual_answer": "EXCLUDED",
            },
            json.dumps(original),
            report,
        )
        inventory = (
            prompt.user_payload.split("# Declared IDs and editable records", 1)[1]
            .split("```json\n", 1)[1]
            .split("\n```", 1)[0]
        )
        inventory = json.loads(inventory)
        self.assertEqual(prompt.schema_version, "0.2")
        self.assertEqual(
            inventory["statement_ids"], ["s1", "s2", "s3", "s4", "s5", "s6"]
        )
        self.assertEqual(inventory["group_ids"], ["g1"])
        self.assertEqual(inventory["editable_statement_or_group_ids"], ["s2"])
        self.assertEqual(inventory["editable_statement_ids"], ["s2"])
        self.assertEqual(inventory["editable_group_ids"], [])
        self.assertEqual(inventory["allowed_addition_section_ids"], ["section_a"])
        self.assertEqual(
            [section["id"] for section in inventory["sections"]],
            ["section_a", "section_b"],
        )
        self.assertNotIn("EXCLUDED", prompt.readable())
        self.assertNotIn(
            "Return one JSON object with exactly these three fields",
            prompt.instructions,
        )
        self.assertTrue(
            correction_preservation(original, section_core(), report)["valid"]
        )

    def test_repair_cannot_reorganize_or_rewrite_unaffected_content(self):
        original = missing_shelf()
        report = validate(original)
        for problem in (
            "heading",
            "order",
            "statement location",
            "group location",
            "removed statement",
            "claim",
            "label",
            "new section",
            "format",
        ):
            with self.subTest(problem=problem):
                corrected = section_core()
                if problem == "heading":
                    corrected["sections"][0]["heading"] = "Different heading"
                    expected = "removed_or_changed_section_heading"
                elif problem == "order":
                    corrected["sections"].reverse()
                    expected = "changed_section_order_or_ids"
                elif problem == "statement location":
                    record = corrected["sections"][0]["statements"].pop(1)
                    corrected["sections"][1]["statements"].append(record)
                    expected = "changed_record_section"
                elif problem == "group location":
                    corrected["sections"][0]["groups"].append(
                        corrected["sections"][1]["groups"].pop()
                    )
                    expected = "changed_record_section"
                elif problem == "removed statement":
                    corrected["sections"][0]["statements"].pop()
                    expected = "removed_record"
                elif problem == "claim":
                    corrected["sections"][0]["statements"][0]["spo"][1] = (
                        "belum_berpindah"
                    )
                    expected = "changed_unaffected_record"
                elif problem == "label":
                    corrected["objects"]["o_box"] = "buku"
                    expected = "removed_or_changed_object"
                elif problem == "new section":
                    corrected["sections"].append(
                        {
                            "id": "extra",
                            "heading": "Extra",
                            "statements": [],
                            "groups": [],
                        }
                    )
                    expected = "changed_section_order_or_ids"
                else:
                    corrected = legacy_core()
                    expected = "changed_core_format"
                preservation = correction_preservation(original, corrected, report)
                self.assertFalse(preservation["valid"])
                self.assertIn(
                    expected, [error["code"] for error in preservation["errors"]]
                )


class SectionRuns(unittest.TestCase):
    def test_supplied_nested_core_stays_intact_and_records_its_actual_version(self):
        core = section_core()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            supplied = root / "core.json"
            write_json(supplied, core)
            with patch("spo_legal.models.adapters.gemini.runtime.load_settings") as settings:
                result = execute(
                    provider="fixture",
                    output_dir=root / "runs",
                    representation_file=supplied,
                    verbalize_only=True,
                )
            settings.assert_not_called()
            self.assertEqual(result.status, "completed_fixture")
            run = result.output_dir
            self.assertEqual(read_json(run / "run.json")["schema_version"], "0.2")
            self.assertEqual(read_json(run / "04_verbalization/input.json"), core)
            self.assertEqual(
                (run / "01_inputs/representation.json").read_bytes(),
                (run / "05_final/representation.json").read_bytes(),
            )
            rendered = (run / "05_final/reconstruction.txt").read_text(encoding="utf-8")
            self.assertLess(rendered.index("Bagian A"), rendered.index("Bagian B"))
            self.assertIn("g1: AND(s1, s2, s3)", rendered)
        copied = verbalizer_input(core)
        copied["sections"][0]["heading"] = "changed"
        self.assertNotEqual(copied, core)
        prompt = compile_verbalizer(core)
        self.assertEqual(prompt.schema_version, "0.2")
        self.assertEqual(
            json.loads(
                prompt.user_payload.split("```json\n", 1)[1].split("\n```", 1)[0]
            ),
            core,
        )

    def run_mocked(self, first, correction):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        packet = root / "packet.json"
        write_json(packet, {"passages": [{"id": "p1", "text": "SOURCE_ONLY"}]})
        with (
            patch(
                "spo_legal.models.adapters.gemini.runtime.load_settings",
                return_value=Settings(("offline-key",), "translator", "verbalizer"),
            ),
            patch("spo_legal.models.adapters.gemini.runtime.Gemini") as client,
        ):
            client.return_value.complete.side_effect = [
                Completion(json.dumps(first), {}),
                Completion(json.dumps(correction), {}),
                Completion("Offline reconstruction", {}),
            ]
            result = execute(
                provider="gemini",
                output_dir=root / "runs",
                packet_file=packet,
                prompt_style="zero-shot",
            )
        return result, client.return_value.complete.call_args_list

    def test_nested_reference_repair_routes_the_accepted_core_and_schema(self):
        edits = {
            "add_objects": {"o_shelf": section_core()["objects"]["o_shelf"]},
            "replace_statements": [],
            "replace_groups": [],
            "add_statements": [],
            "add_groups": [],
        }
        result, calls = self.run_mocked(missing_shelf(), edits)
        self.assertEqual(result.status, "completed")
        self.assertEqual(len(calls), 3)
        run = result.output_dir
        self.assertEqual(read_json(run / "run.json")["schema_version"], "0.2")
        self.assertEqual(read_json(run / "04_verbalization/input.json"), section_core())
        self.assertNotIn("SOURCE_ONLY", (run / "04_verbalization/user.txt").read_text())
        self.assertEqual(
            (run / "03_corrections/01/representation.json").read_bytes(),
            (run / "05_final/representation.json").read_bytes(),
        )
        translator_schema = calls[0].args[0]["generationConfig"]["responseFormat"][
            "text"
        ]["schema"]
        correction_schema = calls[1].args[0]["generationConfig"]["responseFormat"][
            "text"
        ]["schema"]
        self.assertEqual(translator_schema["required"], ["objects", "sections"])
        self.assertEqual(set(correction_schema["required"]), set(edits))
        self.assertFalse(correction_schema["additionalProperties"])

    def test_invalid_repair_cannot_change_format_or_move_a_claim(self):
        moved = section_core()
        moved["sections"][1]["statements"].append(
            moved["sections"][0]["statements"].pop(1)
        )
        for correction, category in (
            (legacy_core(), "invalid_reference_edits"),
            (moved, "invalid_reference_edits"),
        ):
            with self.subTest(category=category):
                result, calls = self.run_mocked(missing_shelf(), correction)
                self.assertEqual(result.failure_category, category)
                self.assertEqual(len(calls), 2)
                self.assertFalse((result.output_dir / "04_verbalization").exists())
                self.assertFalse((result.output_dir / "05_final").exists())

    def test_active_translator_rejects_a_flat_model_response(self):
        result, calls = self.run_mocked(legacy_core(), legacy_core())
        self.assertEqual(result.failure_category, "invalid_representation")
        self.assertEqual(len(calls), 1)
        report = read_json(result.output_dir / "02_translation/validation.json")
        self.assertIn(
            "unexpected_schema_version", [error["code"] for error in report["errors"]]
        )


if __name__ == "__main__":
    unittest.main()
