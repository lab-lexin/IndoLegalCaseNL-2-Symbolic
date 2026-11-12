"""Batch boundaries: verify sources, keep existing outputs, and record actual runs."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from spo_legal.execution.runners.batch import main
from spo_legal.execution.runners.case import RunResult
from spo_legal.artifacts.recorder import write_json


class BatchBoundaries(unittest.TestCase):
    def make_manifest(self, root: Path, *, valid: bool = True) -> Path:
        source = root / "source.xml"
        source.write_bytes(b"court passage\n")
        packet = {
            "packet_id": "one",
            "case_id": "case-one",
            "source": {
                "path": "source.xml",
                "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            },
            "passages": [
                {
                    "id": "p1",
                    "text": "court passage" if valid else "different text",
                    "line": 1,
                    "column_start": 0,
                    "column_end": 13,
                }
            ],
            "context": [],
            "selection": {"start_line": 1, "end_line": 1},
        }
        write_json(root / "packet.json", packet)
        manifest = {
            "entries": [
                {
                    "packet_id": "one",
                    "case_id": "case-one",
                    "case_label": "Example judgment",
                    "packet_path": "packet.json",
                    "source_path": "source.xml",
                    "source_sha256": packet["source"]["sha256"],
                    "start_line": 1,
                    "end_line": 1,
                }
            ],
        }
        target = root / "manifest.json"
        write_json(target, manifest)
        return target

    def run_batch(self, root: Path, manifest: Path, output: Path) -> int:
        with (
            patch("spo_legal.execution.runners.batch.PROJECT_ROOT", root),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            return main(["--manifest", str(manifest), "--output-dir", str(output)])

    def test_invalid_source_prevents_model_calls(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = self.make_manifest(root, valid=False)
            output = root / "batch"
            with patch("spo_legal.execution.runners.batch.execute") as execute:
                self.assertEqual(self.run_batch(root, manifest, output), 2)
            execute.assert_not_called()
            self.assertFalse(
                json.loads((output / "packet_validation.json").read_text())["valid"]
            )

    def test_existing_batch_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = self.make_manifest(root)
            output = root / "batch"
            output.mkdir()
            sentinel = output / "summary.json"
            sentinel.write_text("original evidence", encoding="utf-8")
            with patch("spo_legal.execution.runners.batch.execute") as execute:
                self.assertEqual(self.run_batch(root, manifest, output), 2)
            execute.assert_not_called()
            self.assertEqual(sentinel.read_text(), "original evidence")

    def test_completed_run_is_recorded_with_resolvable_path_and_actual_models(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = self.make_manifest(root)
            output = root / "batch"

            def complete(**options):
                directory = options["output_dir"] / "test-run"
                directory.mkdir(parents=True)
                write_json(
                    directory / "run.json",
                    {
                        "requested_models": {
                            "translator": "configured-model",
                            "verbalizer": "configured-model",
                        },
                        "corrections": [],
                        "validation": {
                            "accepted_representation": "02_translation/representation.json"
                        },
                    },
                )
                return RunResult(
                    "completed", directory, 0, translation_outcome="first_pass_valid"
                )

            with patch("spo_legal.execution.runners.batch.execute", side_effect=complete):
                self.assertEqual(self.run_batch(root, manifest, output), 0)
            summary = json.loads((output / "summary.json").read_text())
            row = summary["cases"][0]
            self.assertTrue((output / row["run_path"] / "run.json").exists())
            self.assertEqual(row["requested_models"]["translator"], "configured-model")
            self.assertEqual(row["translation_outcome"], "first_pass_valid")


if __name__ == "__main__":
    unittest.main()
