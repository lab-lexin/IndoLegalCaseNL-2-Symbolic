"""Check correction bounds, original retention, source isolation, and accepted-core routing."""

from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from spo_legal.artifacts.layout import stage_file
from spo_legal.models.adapters.gemini.settings import (
    Settings,
)
from spo_legal.execution.runners.case import execute
from spo_legal.errors import InputError


def valid_core():
    return {
        "objects": {"o_actor": "Rina", "o_book": "buku"},
        "sections": [
            {
                "id": "section_a",
                "heading": "Pengambilan buku",
                "statements": [{"id": "s1", "spo": ["o_actor", "mengambil", "o_book"]}],
                "groups": [],
            }
        ],
    }


def missing_object():
    core = valid_core()
    del core["objects"]["o_book"]
    return core


def edit_response(**operations):
    return {
        "add_objects": {},
        "replace_statements": [],
        "replace_groups": [],
        "add_statements": [],
        "add_groups": [],
        **operations,
    }


class Response:
    status = 200

    def __init__(self, text):
        self.text = text

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(
            {
                "candidates": [
                    {
                        "content": {"parts": [{"text": self.text}]},
                        "finishReason": "STOP",
                    }
                ],
                "modelVersion": "returned-model",
            }
        ).encode()


class ReferenceCorrection(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.packet = self.root / "packet.json"
        self.packet.write_text(
            json.dumps(
                {
                    "passages": [{"id": "p1", "text": "Rina mengambil buku."}],
                    "context": [],
                    "selection_notes": "NOT_MODEL_INPUT",
                    "manual_answer": "NOT_GOLD_INPUT",
                }
            ),
            encoding="utf-8",
        )
        self.settings = Settings(
            ("PRIVATE_TEST_KEY",), "same-translator", "same-verbalizer"
        )

    def run_outputs(self, *outputs, **options):
        responses = [
            item if isinstance(item, BaseException) else Response(item)
            for item in outputs
        ]
        with (
            patch("spo_legal.models.adapters.gemini.runtime.load_settings", return_value=self.settings),
            patch("spo_legal.models.adapters.gemini.client.urlopen", side_effect=responses) as opened,
        ):
            result = execute(
                provider="gemini",
                packet_file=self.packet,
                output_dir=self.root / "runs",
                **options,
            )
        return result, opened.call_args_list

    def read(self, result, name):
        return json.loads((result.output_dir / name).read_text(encoding="utf-8"))

    def test_success_preserves_original_and_sends_only_corrected_core_to_verbalizer(
        self,
    ):
        original = json.dumps(missing_object())
        edits = edit_response(add_objects={"o_book": "buku"})
        corrected = json.dumps(edits)
        result, calls = self.run_outputs(original, corrected, "Rina mengambil buku.")
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.translation_outcome, "valid_after_reference_correction")
        self.assertEqual(len(calls), 3)
        self.assertEqual(
            (result.output_dir / "02_translation/response.txt").read_text(
                encoding="utf-8"
            ),
            original,
        )
        self.assertEqual(
            self.read(result, "02_translation/representation.json"), missing_object()
        )
        self.assertFalse(self.read(result, "02_translation/validation.json")["valid"])
        self.assertTrue(self.read(result, "03_corrections/01/validation.json")["valid"])
        self.assertEqual(self.read(result, "03_corrections/01/edits.json"), edits)
        self.assertTrue(
            self.read(result, "03_corrections/01/edits_validation.json")["valid"]
        )
        self.assertEqual(
            (result.output_dir / "03_corrections/01/response.txt").read_text(),
            corrected,
        )
        self.assertEqual(
            self.read(result, "03_corrections/01/representation.json"), valid_core()
        )
        self.assertEqual(self.read(result, "04_verbalization/input.json"), valid_core())
        run = self.read(result, "run.json")
        self.assertEqual(
            run["validation"],
            {
                "initial_valid": False,
                "correction_attempted": True,
                "corrected_valid": True,
                "accepted_representation": "03_corrections/01/representation.json",
            },
        )
        for stage, call in zip(
            ("translator", "reference_correction", "verbalizer"), calls
        ):
            saved = (result.output_dir / stage_file(stage, "request.json")).read_bytes()
            self.assertEqual(saved, call.args[0].data)
            self.assertEqual(
                run["prompts"][stage]["request_sha256"],
                hashlib.sha256(saved).hexdigest(),
            )
            self.assertEqual(json.loads(saved)["generationConfig"]["temperature"], 1.0)
            self.assertNotIn(b"PRIVATE_TEST_KEY", saved)
        for call in calls[:2]:
            self.assertIn("/models/same-translator:", call.args[0].full_url)
        self.assertIn("/models/same-verbalizer:", calls[2].args[0].full_url)
        correction_payload = (
            result.output_dir / "03_corrections/01/user.txt"
        ).read_text(encoding="utf-8")
        self.assertIn("Rina mengambil buku.", correction_payload)
        self.assertIn(json.dumps(missing_object(), indent=2), correction_payload)
        self.assertIn("$.sections[0].statements[0].spo[2]", correction_payload)
        self.assertIn("undeclared_reference", correction_payload)
        self.assertIn('"reference": "o_book"', correction_payload)
        self.assertIn('"record_id": "s1"', correction_payload)
        self.assertNotIn("NOT_MODEL_INPUT", correction_payload)
        self.assertNotIn("NOT_GOLD_INPUT", correction_payload)
        self.assertNotIn("# Synthetic demonstrations", correction_payload)
        verbalizer = json.loads(calls[2].args[0].data)
        self.assertNotIn("Selected source packet", json.dumps(verbalizer))
        self.assertNotIn("Local validation errors", json.dumps(verbalizer))

    def test_still_invalid_correction_stops_after_one_call_and_keeps_both_reports(self):
        original = json.dumps(missing_object())
        result, calls = self.run_outputs(
            original, json.dumps(edit_response()), reference_corrections=1
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            result.translation_outcome, "invalid_after_reference_correction"
        )
        self.assertEqual(result.failure_category, "invalid_representation")
        self.assertFalse(self.read(result, "02_translation/validation.json")["valid"])
        self.assertFalse(
            self.read(result, "03_corrections/01/validation.json")["valid"]
        )
        self.assertIsNone(
            self.read(result, "run.json")["validation"]["accepted_representation"]
        )
        self.assertFalse((result.output_dir / "04_verbalization/input.json").exists())
        self.assertFalse((result.output_dir / "05_final/reconstruction.txt").exists())
        self.assertEqual(
            self.read(result, "failure.json")["stage"],
            "reference_correction_validation",
        )

    def test_malformed_correction_keeps_initial_output_and_stops(self):
        original = json.dumps(missing_object())
        result, calls = self.run_outputs(original, "not JSON")
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.failure_category, "invalid_reference_edits_json")
        self.assertEqual(result.translation_outcome, "rejected_reference_edits")
        self.assertEqual(
            self.read(result, "02_translation/representation.json"), missing_object()
        )
        self.assertFalse(
            self.read(result, "03_corrections/01/edits_validation.json")["valid"]
        )
        self.assertFalse((result.output_dir / "04_verbalization/input.json").exists())

        attempt = self.read(result, "run.json")["corrections"][0]
        self.assertFalse(attempt["edits_valid"])
        self.assertIsNone(attempt["valid"])
        self.assertFalse(
            (result.output_dir / "03_corrections/01/representation.json").exists()
        )

    def test_complete_core_cannot_bypass_edit_contract_by_removing_every_claim(self):
        empty = valid_core()
        empty["objects"] = {}
        empty["sections"][0]["statements"] = []
        result, calls = self.run_outputs(
            json.dumps(missing_object()), json.dumps(empty)
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.failure_category, "invalid_reference_edits")
        self.assertEqual(result.translation_outcome, "rejected_reference_edits")
        self.assertFalse(
            self.read(result, "03_corrections/01/edits_validation.json")["valid"]
        )
        self.assertIsNone(
            self.read(result, "run.json")["validation"]["accepted_representation"]
        )
        self.assertEqual(
            self.read(result, "02_translation/representation.json"), missing_object()
        )
        self.assertFalse((result.output_dir / "04_verbalization/input.json").exists())

    def test_initial_valid_output_skips_correction(self):
        result, calls = self.run_outputs(
            json.dumps(valid_core()), "Rina mengambil buku."
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.translation_outcome, "first_pass_valid")
        self.assertFalse(
            self.read(result, "run.json")["validation"]["correction_attempted"]
        )
        self.assertFalse((result.output_dir / "03_corrections/01/prompt.txt").exists())

    def test_disabled_correction_stops_on_initial_reference_error(self):
        result, calls = self.run_outputs(
            json.dumps(missing_object()), reference_corrections=0
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(result.translation_outcome, "invalid_initial_representation")
        self.assertFalse((result.output_dir / "03_corrections/01/prompt.txt").exists())

    def test_nonreference_failures_do_not_trigger_correction(self):
        wrong_shape = copy.deepcopy(valid_core())
        wrong_shape["sections"][0]["statements"][0]["spo"] = ["o_actor", "mengambil"]
        mixed = missing_object()
        mixed["unexpected_field"] = "value"
        for output in ("not JSON", json.dumps(wrong_shape), json.dumps(mixed)):
            with self.subTest(output=output):
                result, calls = self.run_outputs(output)
                self.assertEqual(len(calls), 1)
                self.assertFalse(
                    (result.output_dir / "03_corrections/01/prompt.txt").exists()
                )

    def test_invalid_group_object_member_triggers_same_bounded_correction(self):
        initial = valid_core()
        initial["sections"][0]["groups"] = [
            {"id": "g1", "operator": "AND", "members": ["o_actor"]}
        ]
        corrected = valid_core()
        corrected["sections"][0]["groups"] = [
            {"id": "g1", "operator": "AND", "members": ["s1"]}
        ]
        result, calls = self.run_outputs(
            json.dumps(initial),
            json.dumps(
                edit_response(replace_groups=corrected["sections"][0]["groups"])
            ),
            "Rina mengambil buku.",
        )
        self.assertEqual(len(calls), 3)
        self.assertEqual(result.translation_outcome, "valid_after_reference_correction")
        self.assertIn(
            "expected_statement_or_group_reference",
            (result.output_dir / "03_corrections/01/user.txt").read_text(),
        )

    def test_string_null_feedback_identifies_every_offending_target(self):
        initial = valid_core()
        initial["sections"][0]["statements"] = [
            {"id": "s1", "spo": ["o_book", "belum_dijual", "null"]},
            {"id": "s2", "spo": ["o_book", "berpindah", "null"]},
        ]
        corrected = copy.deepcopy(initial)
        for statement in corrected["sections"][0]["statements"]:
            statement["spo"][2] = None
        result, calls = self.run_outputs(
            json.dumps(initial),
            json.dumps(
                edit_response(replace_statements=corrected["sections"][0]["statements"])
            ),
            "Buku belum dijual dan berpindah.",
        )
        self.assertEqual(len(calls), 3)
        self.assertEqual(result.translation_outcome, "valid_after_reference_correction")
        report = self.read(result, "02_translation/validation.json")
        self.assertEqual(
            [error["reference"] for error in report["errors"]], ["null", "null"]
        )
        self.assertEqual(
            [error["record_id"] for error in report["errors"]], ["s1", "s2"]
        )
        self.assertEqual(
            self.read(result, "03_corrections/01/representation.json"), corrected
        )
        self.assertEqual(
            self.read(result, "02_translation/representation.json"), initial
        )

    def test_provider_failure_during_correction_preserves_initial_failure_and_stops(
        self,
    ):
        failure = URLError(ConnectionRefusedError("PRIVATE_TEST_KEY"))
        result, calls = self.run_outputs(json.dumps(missing_object()), failure)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.translation_outcome, "reference_correction_incomplete")
        self.assertEqual(result.failure_category, "connection_refused")
        self.assertFalse(self.read(result, "02_translation/validation.json")["valid"])
        self.assertTrue(
            (result.output_dir / "03_corrections/01/metadata.json").exists()
        )
        self.assertFalse((result.output_dir / "04_verbalization/input.json").exists())
        self.assertNotIn(
            "PRIVATE_TEST_KEY", (result.output_dir / "failure.json").read_text()
        )

    def test_fixture_and_manual_core_never_trigger_model_correction(self):
        supplied = self.root / "core.json"
        supplied.write_text(json.dumps(missing_object()), encoding="utf-8")
        cases = (
            {
                "provider": "fixture",
                "packet_file": self.packet,
                "representation_file": supplied,
            },
            {
                "provider": "gemini",
                "representation_file": supplied,
                "verbalize_only": True,
            },
        )
        for options in cases:
            with (
                self.subTest(options=options),
                patch("spo_legal.models.adapters.gemini.runtime.load_settings") as loaded,
                patch("spo_legal.models.adapters.gemini.client.urlopen") as opened,
            ):
                result = execute(output_dir=self.root / "runs", **options)
            self.assertEqual(result.failure_category, "invalid_representation")
            loaded.assert_not_called()
            opened.assert_not_called()
            self.assertFalse(
                (result.output_dir / "03_corrections/01/prompt.txt").exists()
            )

    def test_second_correction_uses_latest_output_and_new_errors(self):
        initial = missing_object()
        first = valid_core()
        first["sections"][0]["statements"].append(
            {"id": "s2", "spo": ["o_actor", "memberikan", "o_testimony"]}
        )
        second = copy.deepcopy(first)
        second["objects"]["o_testimony"] = "keterangan"
        result, calls = self.run_outputs(
            json.dumps(initial),
            json.dumps(
                edit_response(
                    add_objects={"o_book": "buku"},
                    add_statements=[
                        {
                            "section_id": "section_a",
                            **first["sections"][0]["statements"][1],
                        }
                    ],
                )
            ),
            json.dumps(edit_response(add_objects={"o_testimony": "keterangan"})),
            "Rekonstruksi.",
        )
        self.assertEqual(result.status, "completed")
        self.assertEqual(len(calls), 4)
        run = self.read(result, "run.json")
        self.assertEqual(
            run["validation"]["accepted_representation"],
            "03_corrections/02/representation.json",
        )
        self.assertEqual([item["error_count"] for item in run["corrections"]], [1, 0])
        self.assertTrue(all(item["preservation_valid"] for item in run["corrections"]))
        payload = (result.output_dir / "03_corrections/02/user.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn(json.dumps(first, indent=2), payload)
        self.assertIn('"reference": "o_testimony"', payload)
        feedback = payload.split("# Local validation errors", 1)[1]
        self.assertNotIn('"reference": "o_book"', feedback)
        self.assertIn("# Declared IDs and editable records", payload)
        self.assertEqual(self.read(result, "04_verbalization/input.json"), second)
        first_input = self.read(result, "03_corrections/01/input.json")
        second_input = self.read(result, "03_corrections/02/input.json")
        self.assertEqual(first_input["previous_representation"], initial)
        self.assertEqual(second_input["previous_representation"], first)
        self.assertNotIn("add_objects", second_input["previous_representation"])
        self.assertEqual(
            first_input["validation"],
            self.read(result, "02_translation/validation.json"),
        )
        self.assertEqual(
            second_input["validation"],
            self.read(result, "03_corrections/01/validation.json"),
        )
        self.assertEqual(self.read(result, "05_final/representation.json"), second)
        self.assertTrue(self.read(result, "05_final/validation.json")["valid"])
        self.assertEqual(
            self.read(result, "02_translation/representation.json"), initial
        )
        self.assertEqual(
            self.read(result, "03_corrections/01/representation.json"), first
        )
        for stage, call in zip(
            (
                "translator",
                "reference_correction",
                "reference_correction_2",
                "verbalizer",
            ),
            calls,
        ):
            saved = (result.output_dir / stage_file(stage, "request.json")).read_bytes()
            self.assertEqual(saved, call.args[0].data)
            self.assertEqual(
                run["prompts"][stage]["request_sha256"],
                hashlib.sha256(saved).hexdigest(),
            )

    def test_default_bound_stops_after_two_invalid_corrections(self):
        output = json.dumps(missing_object())
        result, calls = self.run_outputs(
            output, json.dumps(edit_response()), json.dumps(edit_response())
        )
        self.assertEqual(len(calls), 3)
        self.assertEqual(
            result.translation_outcome, "invalid_after_reference_correction"
        )
        self.assertEqual(len(self.read(result, "run.json")["corrections"]), 2)
        self.assertFalse((result.output_dir / "04_verbalization/input.json").exists())

    def test_delete_operation_is_rejected_before_assembling_a_candidate(self):
        initial = missing_object()
        initial["sections"][0]["statements"].append(
            {"id": "s2", "spo": ["o_actor", "bernama", None]}
        )
        edits = edit_response(add_objects={"o_book": "buku"}, delete_statements=["s2"])
        result, calls = self.run_outputs(json.dumps(initial), json.dumps(edits))
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.failure_category, "invalid_reference_edits")
        self.assertFalse(
            self.read(result, "03_corrections/01/edits_validation.json")["valid"]
        )
        self.assertEqual(
            self.read(result, "failure.json")["stage"],
            "reference_correction_edits",
        )
        self.assertFalse((result.output_dir / "04_verbalization/input.json").exists())

    def test_correction_cannot_rewrite_unaffected_claim_or_existing_label(self):
        initial = missing_object()
        initial["sections"][0]["statements"].append(
            {"id": "s2", "spo": ["o_actor", "bernama", None]}
        )
        for change in ("claim", "label"):
            edits = edit_response(add_objects={"o_book": "buku"})
            if change == "claim":
                edits["replace_statements"] = [
                    {"id": "s2", "spo": ["o_actor", "bersalah", None]}
                ]
            else:
                edits["add_objects"]["o_actor"] = "Budi"
            with self.subTest(change=change):
                result, calls = self.run_outputs(json.dumps(initial), json.dumps(edits))
                self.assertEqual(len(calls), 2)
                self.assertEqual(result.failure_category, "invalid_reference_edits")
                self.assertFalse(
                    (result.output_dir / "04_verbalization/input.json").exists()
                )

    def test_correction_introducing_nonreference_error_is_not_retried(self):
        edits = edit_response(
            replace_statements=[{"id": "s1", "spo": ["s1", "berdasarkan", None]}]
        )
        result, calls = self.run_outputs(
            json.dumps(missing_object()), json.dumps(edits)
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            result.translation_outcome, "invalid_after_reference_correction"
        )
        self.assertFalse(
            (result.output_dir / "03_corrections/02/request.json").exists()
        )
        self.assertTrue(
            self.read(result, "03_corrections/01/edits_validation.json")["valid"]
        )
        self.assertTrue(
            self.read(result, "03_corrections/01/preservation.json")["valid"]
        )
        self.assertIn(
            "cyclic_statement_or_group_reference",
            [
                error["code"]
                for error in self.read(result, "03_corrections/01/validation.json")[
                    "errors"
                ]
            ],
        )
        self.assertFalse((result.output_dir / "04_verbalization").exists())

    def test_correction_limit_rejects_more_than_two_before_creating_run(self):
        output = self.root / "uncreated"
        for limit in (-1, 3, True, 0.5, "1"):
            with (
                self.subTest(limit=limit),
                self.assertRaisesRegex(InputError, "invalid_reference_corrections"),
            ):
                execute(
                    provider="fixture", output_dir=output, reference_corrections=limit
                )
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
