"""Relocate flat run artifacts without changing saved requests, responses, or cores."""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from spo_legal.artifacts import (  # noqa: E402
    ARTIFACT_LAYOUT_VERSION,
    stage_directory,
    stage_file,
    write_run_guide,
)
from spo_legal.pipeline import write_json  # noqa: E402
from spo_legal.schema import read_json, validate  # noqa: E402


def relocated_path(name: str, *, supplied_core: bool) -> str:
    """Map old filenames to stages; unknown artifacts stop migration before edits."""
    if name == "packet.json":
        return stage_file("input", name)
    if name == "representation_input_raw.txt":
        return stage_file("input", "representation.txt")
    if name in {"representation.json", "validation.json"}:
        return stage_file("input" if supplied_core else "translator", name)
    if name == "reconstruction.txt":
        return stage_file("final", name)
    if name == "human_review.md":
        return "review.md"
    match = re.fullmatch(
        r"(translator|verbalizer|reference_correction(?:_[1-9][0-9]*)?)_(.+)", name
    )
    if match:
        stage, filename = match.groups()
        if filename in {
            "input.json",
            "system.txt",
            "user.txt",
            "prompt.txt",
            "request.json",
            "raw.txt",
            "metadata.json",
            "representation.json",
            "validation.json",
            "preservation.json",
        }:
            return stage_file(
                stage, "response.txt" if filename == "raw.txt" else filename
            )
    raise ValueError(f"unrecognized_run_artifact: {name}")


def migrate_run(directory: Path, runs_root: Path) -> int:
    """Preflight every file move and record its original byte hash for verification."""
    directory = directory.resolve()
    if not directory.is_relative_to(runs_root.resolve()):
        raise ValueError("run_outside_runs_root")
    metadata = read_json(directory / "run.json")
    if metadata.get("artifact_layout_version") == ARTIFACT_LAYOUT_VERSION:
        return 0
    supplied_core = metadata.get("mode") == "verbalize"
    moves = []
    for source in sorted(directory.iterdir()):
        if source.name in {"run.json", "failure.json"}:
            continue
        if not source.is_file():
            raise ValueError("unexpected_legacy_directory")
        relative = relocated_path(source.name, supplied_core=supplied_core)
        target = (directory / relative).resolve()
        if not target.is_relative_to(directory) or target.exists():
            raise ValueError("unsafe_or_existing_migration_target")
        moves.append(
            {
                "from": source.name,
                "to": relative,
                "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            }
        )

    accepted = metadata.get("validation", {}).get("accepted_representation")
    if accepted is None and supplied_core and metadata["status"] == "completed":
        accepted = "representation.json"
    if accepted is not None:
        relocated_path(accepted, supplied_core=supplied_core)
    for stage in metadata.get("prompts", {}):
        stage_directory(stage)
    for correction in metadata.get("corrections", []):
        stage_directory(correction["stage"])
    if accepted is not None and not validate(read_json(directory / accepted))["valid"]:
        raise ValueError("legacy_accepted_core_is_invalid")
    original = directory / "run.original.json"
    if original.exists() or (directory / "layout_migration.json").exists():
        raise ValueError("migration_already_started")

    original.write_bytes((directory / "run.json").read_bytes())
    migration = {
        "layout_version": ARTIFACT_LAYOUT_VERSION,
        "original_run_sha256": hashlib.sha256(original.read_bytes()).hexdigest(),
        "files": moves,
        "status": "in_progress",
    }
    write_json(directory / "layout_migration.json", migration)
    for move in moves:
        target = directory / move["to"]
        target.parent.mkdir(parents=True, exist_ok=True)
        (directory / move["from"]).rename(target)
        if hashlib.sha256(target.read_bytes()).hexdigest() != move["sha256"]:
            raise ValueError("migrated_bytes_changed")

    metadata["artifact_layout_version"] = ARTIFACT_LAYOUT_VERSION
    metadata["artifacts"] = {"review": "review.md"}
    for stage in metadata.get("prompts", {}):
        metadata["prompts"][stage]["directory"] = stage_directory(stage)
    for correction in metadata.get("corrections", []):
        correction["directory"] = stage_directory(correction["stage"])
    if accepted is not None:
        accepted = relocated_path(accepted, supplied_core=supplied_core)
        metadata.setdefault("validation", {})["accepted_representation"] = accepted
        final = directory / stage_directory("final")
        final.mkdir(exist_ok=True)
        (final / "representation.json").write_bytes((directory / accepted).read_bytes())
        (final / "validation.json").write_bytes(
            (directory / accepted).with_name("validation.json").read_bytes()
        )
        metadata["artifacts"].update(
            {
                "accepted_attempt": accepted,
                "final_representation": stage_file("final", "representation.json"),
                "final_validation": stage_file("final", "validation.json"),
            }
        )
    if (directory / stage_file("final", "reconstruction.txt")).exists():
        metadata["artifacts"]["reconstruction"] = stage_file(
            "final", "reconstruction.txt"
        )

    if metadata.get("corrections"):
        source = read_json(directory / stage_file("translator", "input.json"))
        previous_stage = "translator"
        for correction in metadata["corrections"]:
            stage = correction["stage"]
            write_json(
                directory / stage_file(stage, "input.json"),
                {
                    "source": source,
                    "previous_response": (
                        directory / stage_file(previous_stage, "response.txt")
                    ).read_text(encoding="utf-8"),
                    "validation": read_json(
                        directory / stage_file(previous_stage, "validation.json")
                    ),
                    "reconstructed_from_saved_artifacts": True,
                },
            )
            previous_stage = stage

    migration["status"] = "completed"
    write_json(directory / "layout_migration.json", migration)
    write_json(directory / "run.json", metadata)
    write_run_guide(directory, metadata)
    return len(moves)


def main() -> int:
    runs_root = (PROJECT_ROOT / "runs").resolve()
    count = 0
    for metadata_file in sorted(runs_root.rglob("run.json")):
        changed = migrate_run(metadata_file.parent, runs_root)
        if changed:
            count += 1
            print(
                f"Reorganized {metadata_file.parent.relative_to(runs_root)}: {changed} artifacts"
            )
    print(
        f"Reorganized {count} runs. Historical bytes are recorded in layout_migration.json."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
