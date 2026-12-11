"""Prepare independent silver-generation batches; never load credentials or call models."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from copy import deepcopy
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = Path("configs/sft/plan.json")
REQUIRED_COLUMNS = {
    "packet_id", "case_id", "packet_path", "packet_sha256", "source_sha256",
}


def project_path(value: str) -> Path:
    path = (PROJECT_ROOT / value).resolve()
    if not path.is_relative_to(PROJECT_ROOT):
        raise ValueError("Preparation paths must stay inside this project.")
    return path


def relative(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def read_selection(role: str, source: dict) -> tuple[list[str], list[dict]]:
    """Read the pinned split in its existing order without rewriting its packets."""
    path = project_path(source["path"])
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError(f"{role}: split CSV changed; review the plan before preparing.")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    fields = reader.fieldnames or []
    if len(fields) != len(set(fields)) or not REQUIRED_COLUMNS <= set(fields):
        raise ValueError(f"{role}: invalid split CSV columns.")
    rows = list(reader)
    if not rows or len(rows) != source["cases"]:
        raise ValueError(f"{role}: unexpected split size.")
    seen = set()
    for row in rows:
        if None in row or None in row.values() or any(not row[key] for key in REQUIRED_COLUMNS):
            raise ValueError(f"{role}: incomplete split row.")
        if row["packet_id"] in seen:
            raise ValueError(f"{role}: duplicate packet ID.")
        seen.add(row["packet_id"])
        # Packet bytes/slices are checked by the normal runner before generation.
        if role != "test" and not project_path(row["packet_path"]).is_file():
            raise ValueError(f"{role}: packet file is unavailable.")
    return fields, rows


def require_disjoint(selections: dict[str, tuple[list[str], list[dict]]]) -> None:
    """The test split is an exclusion guard, never a generation selection."""
    roles = list(selections)
    for index, left in enumerate(roles):
        for right in roles[index + 1:]:
            for key in ("packet_id", "case_id", "source_sha256"):
                a = {row[key] for row in selections[left][1]}
                b = {row[key] for row in selections[right][1]}
                if a & b:
                    raise ValueError(f"{left}/{right}: overlapping {key} values.")


def batch_selections(train: list[dict], validation: list[dict], sizes: dict):
    first, following = sizes["first_train"], sizes["remaining_train"]
    if any(type(value) is not int or value < 1 for value in (first, following)):
        raise ValueError("Batch sizes must be positive integers.")
    if sizes["order"] != "source_csv" or sizes["validation"] != "all":
        raise ValueError("This plan preserves CSV order and uses the whole validation split.")
    start, number = 0, 1
    while start < len(train):
        end = min(start + (first if number == 1 else following), len(train))
        yield f"train_{number:03d}", "train", start, train[start:end]
        start, number = end, number + 1
    yield "validation_all", "validation", 0, validation


def csv_text(fields: list[str], rows: list[dict]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def prepare(plan_path: Path) -> Path:
    """Materialize configs and selection manifests, with no automatic batch queue."""
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    if plan.get("format_version") != 1:
        raise ValueError("Unsupported preparation plan version.")
    data_root = project_path(plan["data_root"])
    if not data_root.is_relative_to(PROJECT_ROOT / "data"):
        raise ValueError("Dataset creation outputs must live under data/.")
    config_root = plan_path.parent / "batches"
    manifests = data_root / "manifests"
    index_file = data_root / "batches.csv"

    sources = plan["sources"]
    if set(sources) != {"train", "validation", "test"}:
        raise ValueError("The plan must identify train, validation and excluded test splits.")
    selections = {role: read_selection(role, source) for role, source in sources.items()}
    require_disjoint(selections)
    base = plan["experiment"]
    if base.get("purpose") != "silver_generation" or base.get("reconstruction") is not False:
        raise ValueError("Dataset creation must be translation-only silver generation.")
    if base.get("translation", {}).get("system") != "staged":
        raise ValueError("This dataset plan selects the staged teacher pipeline.")
    profiles = base["model"]
    for key in ("connection_config", "generation_config"):
        if not project_path(profiles[key]).is_file():
            raise ValueError(f"Missing model profile: {key}.")
    for filename in profiles.get("stage_generation_configs", {}).values():
        if not project_path(filename).is_file():
            raise ValueError("Missing stage generation profile.")

    # Render all preparation artifacts before creating directories. This is not a run.
    artifacts, index = {}, []
    batches = batch_selections(
        selections["train"][1], selections["validation"][1], plan["batching"],
    )
    for name, role, start, rows in batches:
        manifest = manifests / (name + ".csv")
        config_file = config_root / (name + ".json")
        fields = [*selections[role][0]]
        if "case_label" not in fields:
            fields.append("case_label")
        labeled = [{**row, "case_label": f"c{number:04d}"}
                   for number, row in enumerate(rows, 1)]
        manifest_text = csv_text(fields, labeled)
        config = {
            "format_version": 1,
            "experiment_id": name,
            **deepcopy(base),
            "manifest": relative(manifest),
            "output_root": relative(data_root),
        }
        config_text = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
        artifacts[manifest], artifacts[config_file] = manifest_text, config_text
        index.append({
            "batch": name,
            "split": role,
            "cases": len(rows),
            "first_split_row": start + 1,
            "last_split_row": start + len(rows),
            "config": relative(config_file),
            "manifest": relative(manifest),
            "output_directory": relative(data_root / "silver_generation" / name),
            "manifest_sha256": hashlib.sha256(manifest_text.encode("utf-8")).hexdigest(),
            "config_sha256": hashlib.sha256(config_text.encode("utf-8")).hexdigest(),
        })
    artifacts[index_file] = csv_text(list(index[0]), index)

    # A rerun keeps files that are already exactly what this plan renders (for
    # example the committed batch configs) and refuses any that differ.
    for path, text in artifacts.items():
        if path.exists() and path.read_bytes() != text.encode("utf-8"):
            raise ValueError(f"{relative(path)} exists and differs from this plan.")
    written = 0
    for path, text in artifacts.items():
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="") as stream:
            stream.write(text)
        written += 1
    print(f"Prepared {len(index) - 1} training batches and one validation batch "
          f"({written} files written, {len(artifacts) - written} already present).")
    print(f"Batch index: {relative(index_file)}")
    print(f"Future outputs: {relative(data_root / 'silver_generation')}/<batch>/")
    print("No model calls submitted. Each batch is launched independently.")
    return index_file


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    args = parser.parse_args()
    try:
        prepare(project_path(str(args.plan)))
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        print(f"Preparation failed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
