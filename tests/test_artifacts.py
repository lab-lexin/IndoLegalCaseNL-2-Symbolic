"""Run layout preserves stage boundaries and accepted outputs."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from spo_legal.models.contracts import (
    Completion,
    CompletionFailure,
)
from spo_legal.models.adapters.gemini.settings import (
    Settings,
)
from spo_legal.execution.runners.case import execute
from spo_legal.artifacts.recorder import write_json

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
                {"review.md", "run.json"},
            )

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

    def test_verbalizer_failure_keeps_accepted_core_without_final_prose(self):
        core = {
            "objects": CORE["objects"],
            "sections": [
                {
                    "id": "section_a",
                    "heading": "Penjualan buku",
                    "statements": CORE["statements"],
                    "groups": [],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            packet = root / "packet.json"
            write_json(
                packet, {"passages": [{"id": "p1", "text": "Buku telah dijual."}]}
            )
            settings = Settings(("test-key",), "test-translator", "test-verbalizer")
            with (
                patch("spo_legal.models.adapters.gemini.runtime.load_settings", return_value=settings),
                patch("spo_legal.models.adapters.gemini.runtime.Gemini") as client,
            ):
                client.return_value.complete.side_effect = [
                    Completion(json.dumps(core), {}),
                    CompletionFailure("http_403", []),
                ]
                result = execute(
                    provider="gemini", output_dir=root / "runs", packet_file=packet
                )
            run = result.output_dir
            self.assertEqual(result.status, "failed")
            self.assertEqual(
                json.loads((run / "05_final/representation.json").read_text()), core
            )
            self.assertFalse((run / "05_final/reconstruction.txt").exists())


if __name__ == "__main__":
    unittest.main()
