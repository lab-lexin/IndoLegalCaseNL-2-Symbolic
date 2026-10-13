"""Run layout preserves stage boundaries, accepted outputs, and historical bytes."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.reorganize_runs import migrate_run
from spo_legal.gemini import Completion, CompletionFailure, Settings
from spo_legal.pipeline import execute, write_json
from spo_legal.schema import validate

CORE = {
    "objects": {"o_book": "buku"},
    "statements": [{"id": "s1", "spo": ["o_book", "telah_dijual", None]}],
    "groups": [],
}


class RunLayout(unittest.TestCase):
    def test_fixture_has_separate_inputs_stages_and_byte_identical_final_core(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            packet = root / "packet.json"
            write_json(
                packet, {"passages": [{"id": "p1", "text": "Buku telah dijual."}]}
            )
            supplied = root / "core.json"
            write_json(supplied, CORE)
            result = execute(
                provider="fixture",
                output_dir=root / "runs",
                packet_file=packet,
                representation_file=supplied,
            )
            run = result.output_dir
            self.assertEqual(result.status, "completed_fixture")
            self.assertEqual(
                (run / "01_inputs/packet.json").read_bytes(), packet.read_bytes()
            )
            self.assertEqual(
                (run / "02_translation/representation.json").read_bytes(),
                (run / "05_final/representation.json").read_bytes(),
            )
            self.assertTrue(
                json.loads((run / "05_final/validation.json").read_text())["valid"]
            )
            self.assertFalse((run / "03_corrections").exists())
            self.assertEqual(
                {p.name for p in run.iterdir() if p.is_file()},
                {"README.md", "review.md", "run.json"},
            )
            self.assertIn("05_final", (run / "README.md").read_text())

    def test_invalid_supplied_core_has_no_final_outputs_or_verbalizer(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            supplied = root / "core.json"
            invalid = {
                **CORE,
                "statements": [{"id": "s1", "spo": ["o_book", "dijual", "missing"]}],
            }
            write_json(supplied, invalid)
            result = execute(
                provider="fixture",
                output_dir=root / "runs",
                representation_file=supplied,
                verbalize_only=True,
            )
            run = result.output_dir
            self.assertEqual(result.status, "failed")
            self.assertTrue((run / "01_inputs/validation.json").exists())
            self.assertFalse((run / "04_verbalization").exists())
            self.assertFalse((run / "05_final").exists())
            self.assertIn(
                "No representation has been accepted", (run / "README.md").read_text()
            )

    def test_migration_preserves_bytes_and_updates_navigation_idempotently(self):
        with tempfile.TemporaryDirectory() as temporary:
            runs = Path(temporary) / "runs"
            run = runs / "legacy"
            run.mkdir(parents=True)
            write_json(
                run / "run.json",
                {
                    "status": "completed",
                    "mode": "translate_then_verbalize",
                    "validation": {"accepted_representation": "representation.json"},
                    "prompts": {"translator": {}},
                    "corrections": [],
                },
            )
            write_json(run / "representation.json", CORE)
            write_json(run / "validation.json", validate(CORE))
            write_json(run / "translator_request.json", {"contents": ["saved request"]})
            (run / "translator_raw.txt").write_bytes(b"unchanged model response\n")
            (run / "reconstruction.txt").write_bytes(b"Buku telah dijual.\n")
            before = {p.name: p.read_bytes() for p in run.iterdir()}
            self.assertGreater(migrate_run(run, runs), 0)
            migration = json.loads((run / "layout_migration.json").read_text())
            for entry in migration["files"]:
                current = (run / entry["to"]).read_bytes()
                self.assertEqual(current, before[entry["from"]])
                self.assertEqual(hashlib.sha256(current).hexdigest(), entry["sha256"])
            self.assertEqual(
                (run / "run.original.json").read_bytes(), before["run.json"]
            )
            metadata = json.loads((run / "run.json").read_text())
            self.assertEqual(
                metadata["validation"]["accepted_representation"],
                "02_translation/representation.json",
            )
            self.assertEqual(
                json.loads((run / "05_final/representation.json").read_text()), CORE
            )
            self.assertEqual(migrate_run(run, runs), 0)

    def test_verbalizer_failure_keeps_accepted_core_without_final_prose(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            packet = root / "packet.json"
            write_json(
                packet, {"passages": [{"id": "p1", "text": "Buku telah dijual."}]}
            )
            settings = Settings(("test-key",), "test-translator", "test-verbalizer")
            with (
                patch("spo_legal.pipeline.load_settings", return_value=settings),
                patch("spo_legal.pipeline.Gemini") as client,
            ):
                client.return_value.complete.side_effect = [
                    Completion(json.dumps(CORE), {}),
                    CompletionFailure("http_403", []),
                ]
                result = execute(
                    provider="gemini", output_dir=root / "runs", packet_file=packet
                )
            run = result.output_dir
            self.assertEqual(result.status, "failed")
            self.assertEqual(
                json.loads((run / "05_final/representation.json").read_text()), CORE
            )
            self.assertFalse((run / "05_final/reconstruction.txt").exists())
            self.assertIn(
                "accepted core remains available", (run / "README.md").read_text()
            )


if __name__ == "__main__":
    unittest.main()
