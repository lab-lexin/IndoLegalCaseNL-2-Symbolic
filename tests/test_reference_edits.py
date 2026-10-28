"""Exercise edit authority, atomic assembly, and the retained Wonosari regression."""

from __future__ import annotations

import copy
import unittest
from pathlib import Path

from spo_legal.correction.edits import (
    apply_reference_edits,
)
from spo_legal.representation.schema import read_json, validate


def incomplete_core():
    return {
        "objects": {"o_actor": "Rina", "o_item": "buku"},
        "sections": [
            {
                "id": "a",
                "heading": "Pengambilan",
                "statements": [
                    {"id": "s1", "spo": ["o_actor", "mengambil", "o_missing"]},
                    {"id": "s2", "spo": ["o_item", "berwarna_merah", None]},
                ],
                "groups": [],
            },
            {
                "id": "b",
                "heading": "Keterangan",
                "statements": [
                    {"id": "s3", "spo": ["s2", "disampaikan_oleh", "o_actor"]}
                ],
                "groups": [],
            },
        ],
    }


def edits(**operations):
    return {
        "add_objects": {},
        "replace_statements": [],
        "replace_groups": [],
        "add_statements": [],
        "add_groups": [],
        **operations,
    }


class RestrictedReferenceEdits(unittest.TestCase):
    def test_allowed_replacement_preserves_other_records_positions_and_input(self):
        initial = incomplete_core()
        snapshot = copy.deepcopy(initial)
        repair = edits(
            replace_statements=[{"id": "s1", "spo": ["o_actor", "mengambil", "o_item"]}]
        )
        candidate, report = apply_reference_edits(initial, repair, validate(initial))
        self.assertTrue(report["valid"])
        self.assertTrue(validate(candidate)["valid"])
        self.assertEqual(initial, snapshot)
        self.assertEqual(
            candidate["sections"][0]["statements"][1],
            initial["sections"][0]["statements"][1],
        )
        self.assertEqual(candidate["sections"][1], initial["sections"][1])
        repair["replace_statements"][0]["spo"][1] = "changed_after_assembly"
        self.assertEqual(
            candidate["sections"][0]["statements"][0]["spo"][1], "mengambil"
        )

    def test_group_repair_can_add_linked_claims_in_affected_section(self):
        initial = incomplete_core()
        initial["sections"][0]["statements"][0]["spo"][2] = "o_item"
        initial["sections"][0]["groups"] = [
            {"id": "g1", "operator": "AND", "members": ["o_actor"]}
        ]
        repair = edits(
            replace_groups=[{"id": "g1", "operator": "AND", "members": ["g2"]}],
            add_statements=[
                {
                    "section_id": "a",
                    "id": "s4",
                    "spo": ["s3", "disampaikan_oleh", "o_actor"],
                }
            ],
            add_groups=[
                {
                    "section_id": "a",
                    "id": "g2",
                    "operator": "AND",
                    "members": ["s1", "s4"],
                }
            ],
        )
        candidate, report = apply_reference_edits(initial, repair, validate(initial))
        self.assertTrue(report["valid"])
        self.assertTrue(validate(candidate)["valid"])
        self.assertEqual(candidate["sections"][1], initial["sections"][1])
        self.assertNotIn("section_id", candidate["sections"][0]["statements"][-1])

    def test_malformed_or_unauthorized_edits_are_rejected_atomically(self):
        initial = incomplete_core()
        snapshot = copy.deepcopy(initial)
        cases = {
            "rewrite unaffected": edits(
                replace_statements=[{"id": "s2", "spo": ["o_item", "hitam", None]}]
            ),
            "overwrite label": edits(add_objects={"o_actor": "Budi"}),
            "existing group type": edits(
                replace_groups=[{"id": "s1", "operator": "AND", "members": ["s2"]}]
            ),
            "duplicate replacement": edits(
                replace_statements=[
                    {"id": "s1", "spo": ["o_actor", "mengambil", "o_item"]}
                ]
                * 2
            ),
            "new ID collision": edits(add_objects={"s2": "barang"}),
            "duplicate addition": edits(
                add_objects={"s4": "barang"},
                add_statements=[
                    {"section_id": "a", "id": "s4", "spo": ["o_actor", "membaca", None]}
                ],
            ),
            "wrong section": edits(
                add_statements=[
                    {"section_id": "b", "id": "s4", "spo": ["o_actor", "membaca", None]}
                ]
            ),
            "missing section": edits(
                add_statements=[{"id": "s4", "spo": ["o_actor", "membaca", None]}]
            ),
            "new section": edits(
                add_groups=[
                    {
                        "section_id": "new",
                        "id": "g2",
                        "operator": "AND",
                        "members": ["s2"],
                    }
                ]
            ),
            "delete": edits(delete_statements=["s2"]),
            "rename": edits(
                replace_statements=[
                    {"id": "renamed", "spo": ["o_actor", "membaca", None]}
                ]
            ),
            "record fields": edits(
                replace_statements=[
                    {"id": "s1", "spo": ["o_actor", "membaca", None], "extra": 1}
                ]
            ),
            "invalid SPO": edits(
                replace_statements=[{"id": "s1", "spo": ["o_actor", "membaca"]}]
            ),
            "bool target": edits(
                replace_statements=[{"id": "s1", "spo": ["o_actor", "membaca", True]}]
            ),
            "nonfinite": edits(
                replace_statements=[
                    {"id": "s1", "spo": ["o_actor", "membaca", float("nan")]}
                ]
            ),
            "invalid label": edits(add_objects={"o_missing": " "}),
            "wrong array type": edits(add_statements={}),
            "wrong record type": edits(add_groups=[None]),
            "invalid ID": edits(
                replace_statements=[{"id": [], "spo": ["o_actor", "membaca", None]}]
            ),
        }
        for name, repair in cases.items():
            with self.subTest(name=name):
                candidate, report = apply_reference_edits(
                    initial, repair, validate(initial)
                )
                self.assertIsNone(candidate)
                self.assertFalse(report["valid"])
                self.assertTrue(report["errors"])
                self.assertEqual(initial, snapshot)

    def test_flat_core_additions_use_null_section_and_preserve_number_targets(self):
        initial = incomplete_core()
        initial = {
            "objects": initial["objects"],
            **{key: initial["sections"][0][key] for key in ("statements", "groups")},
        }
        repair = edits(
            add_objects={"o_missing": "buku kedua"},
            add_statements=[
                {"section_id": None, "id": "s4", "spo": ["o_item", "berjumlah", 2]}
            ],
        )
        candidate, report = apply_reference_edits(initial, repair, validate(initial))
        self.assertTrue(report["valid"])
        self.assertTrue(validate(candidate, expected_version="0.1")["valid"])
        self.assertEqual(candidate["statements"][-1]["spo"][2], 2)
        self.assertIsNone(candidate["statements"][1]["spo"][2])
        repair["add_statements"][0]["section_id"] = "a"
        self.assertIsNone(apply_reference_edits(initial, repair, validate(initial))[0])

    def test_stale_feedback_cannot_expand_edit_authority(self):
        initial = incomplete_core()
        report = validate(initial)
        report["errors"][0]["record_id"] = "s2"
        candidate, result = apply_reference_edits(initial, edits(), report)
        self.assertIsNone(candidate)
        self.assertEqual(result["errors"][0]["code"], "invalid_reference_edit_context")

    def test_second_attempt_cannot_keep_editing_a_record_that_is_now_valid(self):
        initial = incomplete_core()
        first = edits(
            add_objects={"o_missing": "buku kedua"},
            add_statements=[
                {"section_id": "a", "id": "s4", "spo": ["o_actor", "menuju", "o_place"]}
            ],
        )
        assembled, first_report = apply_reference_edits(
            initial, first, validate(initial)
        )
        self.assertTrue(first_report["valid"])
        feedback = validate(assembled)
        self.assertEqual([error["record_id"] for error in feedback["errors"]], ["s4"])
        second = edits(
            add_objects={"o_place": "rumah"},
            replace_statements=[{"id": "s1", "spo": ["o_actor", "membeli", "o_item"]}],
        )
        snapshot = copy.deepcopy(assembled)
        candidate, report = apply_reference_edits(assembled, second, feedback)
        self.assertIsNone(candidate)
        self.assertIn(
            "record_not_editable", [error["code"] for error in report["errors"]]
        )
        self.assertEqual(assembled, snapshot)

    def test_wonosari_unflagged_s22_cannot_be_rewritten(self):
        root = Path(__file__).resolve().parents[1]
        run = (
            root / "runs/development/20261020-five-case-events-v07/wonosari_substantive"
        )
        source = next(run.glob("*/02_translation/representation.json"))
        initial = read_json(source)
        snapshot = copy.deepcopy(initial)
        historical = read_json(
            source.parent.parent / "03_corrections/01/representation.json"
        )
        bad_s22 = next(
            record
            for section in historical["sections"]
            for record in section["statements"]
            if record["id"] == "s22"
        )
        self.assertEqual(bad_s22["spo"][0], "s22")
        report = validate(initial)
        self.assertEqual(
            {error["record_id"] for error in report["errors"]},
            {"s1", "s2", "s3", "s4", "s5"},
        )
        candidate, result = apply_reference_edits(
            initial, edits(replace_statements=[bad_s22]), report
        )
        self.assertIsNone(candidate)
        self.assertIn(
            "record_not_editable", [error["code"] for error in result["errors"]]
        )
        self.assertEqual(initial, snapshot)
        s22 = next(
            record
            for section in initial["sections"]
            for record in section["statements"]
            if record["id"] == "s22"
        )
        self.assertEqual(s22["spo"][0], "s21")


if __name__ == "__main__":
    unittest.main()
