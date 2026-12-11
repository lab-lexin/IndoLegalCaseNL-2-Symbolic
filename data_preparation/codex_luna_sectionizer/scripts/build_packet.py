"""Build pending-review packets from saved line/column selection proposals."""

from __future__ import annotations

# CLI builds use the assigned batch's code; imports still support new initialization.
if __name__ == "__main__":
    from frozen_runtime import build_main

    raise SystemExit(build_main())

import argparse
import bisect
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.parsers.expat import ExpatError
from zipfile import BadZipFile, ZipFile

EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
PHASE_ROOT = EXPERIMENT_ROOT.parent
PROJECT_ROOT = PHASE_ROOT.parent
sys.path.insert(0, str(PROJECT_ROOT))
from data_preparation.xml_source import Source, read_source
from spo_legal.checks.inputs.packet import check_packet


VERSION = "0.9.4"
SELECTION_VERSION = "packet-selection-v4"
SCHEMA_PATH = EXPERIMENT_ROOT / "config/selection.schema.json"
DEFAULT_SCOPE = (
    "Locate the full reasoning block, then each examined article/charge and its "
    "complete element discussions, including Ad 1. Translate element reasoning and "
    "substantive inter-element reasoning; retain routine setup as context. "
    "Exclude the final overall conclusion."
)
CODE_PATHS = [
    Path(__file__),
    EXPERIMENT_ROOT / "scripts/batch.py",
    EXPERIMENT_ROOT / "scripts/frozen_runtime.py",
    PROJECT_ROOT / "data_preparation/xml_source.py",
    PROJECT_ROOT / "data_preparation/paths.py",
    PROJECT_ROOT / "spo_legal/checks/inputs/packet.py",
    PROJECT_ROOT / "spo_legal/representation/__init__.py",
    PROJECT_ROOT / "spo_legal/representation/schema.py",
    PROJECT_ROOT / "spo_legal/errors.py",
]


class SelectionError(ValueError):
    """A proposal cannot be resolved without guessing or changing the source."""

    def __init__(self, code: str, location: str, message: str) -> None:
        super().__init__(message)
        self.record = {"code": code, "location": location, "message": message}


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_json(raw: bytes) -> Any:
    """Reject duplicate keys and non-JSON numeric constants instead of repairing input."""
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for key, value in pairs:
            if key in result:
                raise SelectionError("duplicate_json_key", key, "Duplicate JSON key.")
            result[key] = value
        return result

    def invalid_constant(value: str) -> None:
        raise SelectionError("invalid_json_constant", "$", value)

    return json.loads(
        raw.decode("utf-8-sig"),
        object_pairs_hook=unique_object,
        parse_constant=invalid_constant,
    )


def check_contract(value: Any, schema: dict[str, Any]) -> None:
    """Enforce the small JSON Schema vocabulary used by the local selection contract."""
    kinds = {
        "object": dict, "array": list, "string": str,
        "integer": int, "null": type(None),
    }

    def visit(item: Any, rule: dict[str, Any], location: str) -> None:
        supported = {
            "$schema", "$defs", "$ref", "title", "description", "type",
            "additionalProperties", "required", "properties", "items",
            "minItems", "minLength", "minimum", "const", "enum", "pattern",
        }
        if rule.keys() - supported:
            raise SelectionError("unsupported_schema_rule", location, "Update the contract reader.")
        if "$ref" in rule:
            name = rule["$ref"].removeprefix("#/$defs/")
            visit(item, schema["$defs"][name], location)
            return
        expected = rule.get("type")
        if expected is not None:
            options = expected if isinstance(expected, list) else [expected]
            if not any(type(item) is kinds[option] for option in options):
                raise SelectionError("invalid_type", location, f"Expected {expected}.")
        if "const" in rule and item != rule["const"]:
            raise SelectionError("invalid_constant", location, "Wrong contract version.")
        if "enum" in rule and item not in rule["enum"]:
            raise SelectionError("invalid_choice", location, "Unsupported value.")
        if isinstance(item, dict):
            properties = rule.get("properties", {})
            missing = set(rule.get("required", [])) - item.keys()
            extra = item.keys() - properties.keys()
            if missing or (extra and rule.get("additionalProperties") is False):
                raise SelectionError(
                    "invalid_fields", location,
                    f"Missing: {sorted(missing)}; unexpected: {sorted(extra)}.",
                )
            for key, child in item.items():
                if key in properties:
                    visit(child, properties[key], f"{location}.{key}")
        elif isinstance(item, list):
            if len(item) < rule.get("minItems", 0):
                raise SelectionError("empty_required_array", location, "Too few items.")
            for index, child in enumerate(item):
                visit(child, rule["items"], f"{location}[{index}]")
        elif isinstance(item, str):
            if len(item) < rule.get("minLength", 0):
                raise SelectionError("empty_string", location, "A value is required.")
            if "pattern" in rule and not re.search(rule["pattern"], item):
                raise SelectionError("invalid_pattern", location, "Invalid value.")
        elif type(item) is int and item < rule.get("minimum", item):
            raise SelectionError(
                "invalid_minimum", location, f"Value must be at least {rule['minimum']}."
            )

    visit(value, schema, "$")


@dataclass
class Document:
    """Resolve coordinates against raw decoded text, retaining original XML sections."""

    source: Source
    lines: list[str]
    starts: list[int]

    @classmethod
    def parse(cls, raw: bytes) -> Document:
        source = read_source(raw)
        starts, position = [], 0
        for line in source.text.splitlines(keepends=True):
            starts.append(position)
            position += len(line)
        return cls(source, source.text.splitlines(), starts)

    def resolve(self, span: dict[str, Any], location: str) -> tuple[int, int]:
        """Use 1-based lines, 0-based character columns and an exclusive end."""
        positions = []
        for name in ("start", "end"):
            point = span[name]
            number, column = point["line"], point["column"]
            point_location = f"{location}.{name}"
            if type(number) is not int or not 1 <= number <= len(self.lines):
                raise SelectionError(
                    "invalid_line", point_location,
                    f"Line must be between 1 and {len(self.lines)}.",
                )
            line = self.lines[number - 1]
            valid_column = (
                type(column) is int
                and (0 <= column < len(line) if name == "start" else 0 < column <= len(line))
            )
            if not valid_column:
                raise SelectionError(
                    "invalid_column", point_location,
                    f"Invalid {name} column {column!r} on XML line {number} "
                    f"(length {len(line)}). End after the final included character, "
                    "not at column 0 of the following line.",
                )
            positions.append(self.starts[number - 1] + column)
        start, end = positions
        if start >= end:
            raise SelectionError("reversed_span", location, "Span has no forward text.")
        for name, position in (("start", start), ("end", end - 1)):
            if not any(a <= position < b for a, b, _ in self.source.sections):
                raise SelectionError(
                    "boundary_outside_text", f"{location}.{name}",
                    "Boundary must select XML content rather than markup.",
                )
        return start, end

    def coordinates(self, span: tuple[int, int]) -> dict[str, int]:
        start, end = span
        first = bisect.bisect_right(self.starts, start) - 1
        last = bisect.bisect_right(self.starts, end - 1) - 1
        return {
            "start_line": first + 1, "start_column": start - self.starts[first],
            "end_line": last + 1, "end_column": end - self.starts[last],
        }

    def pieces(
        self, span: tuple[int, int], *, required: bool = True,
    ) -> list[dict[str, Any]]:
        """Split at source lines and section boundaries; never rewrite source wording."""
        start, end = span
        first = bisect.bisect_right(self.starts, start) - 1
        last = bisect.bisect_right(self.starts, end - 1) - 1
        pieces = []
        for index in range(first, last + 1):
            origin = self.starts[index]
            for section_start, section_end, tag in self.source.sections:
                left = max(start, origin, section_start)
                right = min(end, origin + len(self.lines[index]), section_end)
                while left < right and self.source.text[left].isspace():
                    left += 1
                while right > left and self.source.text[right - 1].isspace():
                    right -= 1
                if left >= right:
                    continue
                text = self.source.text[left:right]
                if "<" in text:
                    raise SelectionError(
                        "inline_markup_needs_review", "$", "Selected text contains inline XML."
                    )
                pieces.append({
                    "text": text, "line": index + 1, "section": tag,
                    "column_start": left - origin, "column_end": right - origin,
                })
        if required and not pieces:
            raise SelectionError("empty_span", "$", "No textual source slices were selected.")
        return pieces


def require_order(spans: list[tuple[int, int]], location: str) -> None:
    for previous, current in zip(spans, spans[1:]):
        if previous[1] > current[0]:
            raise SelectionError("overlap_or_reordering", location, "Spans overlap or reorder text.")


def overlaps(left: tuple[int, int], right: tuple[int, int]) -> bool:
    return left[0] < right[1] and right[0] < left[1]


def passage_records(document: Document, spans: list[tuple[int, int]], prefix: str) -> list[dict]:
    """Assign unique IDs to source slices, including fragments sharing a line."""
    records = [piece for span in spans for piece in document.pieces(span, required=False)]
    counts = Counter(record["line"] for record in records)
    seen: Counter[int] = Counter()
    for record in records:
        number = record["line"]
        seen[number] += 1
        suffix = f"_{seen[number]}" if counts[number] > 1 else ""
        record["id"] = f"{prefix}{number}{suffix}"
    return records


def resolve_inside(
    document: Document, span: dict, parent: tuple[int, int], location: str,
) -> tuple[int, int]:
    """Resolve a nonempty textual span and enforce its parent boundary."""
    resolved = document.resolve(span, location)
    if not parent[0] <= resolved[0] < resolved[1] <= parent[1]:
        raise SelectionError("span_outside_parent", location, "Span exceeds its parent range.")
    document.pieces(resolved)
    return resolved


def resolve_analyses(proposal: dict, document: Document, target: tuple[int, int]) -> list[dict]:
    """Check article and element nesting before copying any translation targets."""
    analyses = []
    for index, item in enumerate(proposal["analyses"]):
        location = f"$.analyses[{index}]"
        if not item["elements"] and not item["reasoning"]:
            raise SelectionError(
                "empty_analysis", location,
                "Analysis needs element discussions, substantive reasoning, or both.",
            )
        span = resolve_inside(document, item["span"], target, location + ".span")
        elements = []
        for number, element in enumerate(item["elements"]):
            element_location = f"{location}.elements[{number}]"
            element_span = resolve_inside(
                document, element["span"], span, element_location + ".span",
            )
            elements.append({"heading": element["heading"], "span": element_span})
        require_order([element["span"] for element in elements], location + ".elements")

        reasoning = [
            resolve_inside(document, extra, span, f"{location}.reasoning[{number}]")
            for number, extra in enumerate(item["reasoning"])
        ]
        require_order(reasoning, location + ".reasoning")
        require_order(sorted([element["span"] for element in elements] + reasoning), location)
        analyses.append({
            "articles": item["articles"], "charge": item["charge"], "span": span,
            "elements": elements, "reasoning": reasoning,
        })
    require_order([analysis["span"] for analysis in analyses], "$.analyses")
    return analyses


def remaining_spans(
    parent: tuple[int, int], selected: list[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Retain everything outside the ordered reasoning chunks as context."""
    remaining, position = [], parent[0]
    for start, end in selected:
        if position < start:
            remaining.append((position, start))
        position = end
    if position < parent[1]:
        remaining.append((position, parent[1]))
    return remaining


def ids_inside(document: Document, records: list[dict], span: tuple[int, int]) -> list[str]:
    """Select IDs by exact coordinates, not by a shared physical line number."""
    identifiers = []
    for record in records:
        origin = document.starts[record["line"] - 1]
        if span[0] <= origin + record["column_start"] < origin + record["column_end"] <= span[1]:
            identifiers.append(record["id"])
    return identifiers


def split_at_boundaries(
    spans: list[tuple[int, int]], boundaries: list[int],
) -> list[tuple[int, int]]:
    """Separate context from adjacent article analyses even on one physical line."""
    result = []
    for start, end in spans:
        points = [start, *[point for point in boundaries if start < point < end], end]
        result.extend(zip(points, points[1:]))
    return result


def analysis_index(
    document: Document, analyses: list[dict], passages: list[dict], context: list[dict],
) -> list[dict]:
    """Reference existing slices instead of duplicating text inside the hierarchy."""
    result = []
    for index, analysis in enumerate(analyses, 1):
        identifier = f"a{index}"
        result.append({
            "id": identifier, "articles": analysis["articles"], "charge": analysis["charge"],
            "source_span": document.coordinates(analysis["span"]),
            "passage_ids": ids_inside(document, passages, analysis["span"]),
            "context_ids": ids_inside(document, context, analysis["span"]),
            "elements": [
                {
                    "id": f"{identifier}_u{number}", "heading": element["heading"],
                    "source_span": document.coordinates(element["span"]),
                    "passage_ids": ids_inside(document, passages, element["span"]),
                }
                for number, element in enumerate(analysis["elements"], 1)
            ],
        })
    return result


def assemble(
    proposal: dict, document: Document, source: dict, packet_id: str,
    case_label: str, method: str = "agent_proposal",
) -> dict | None:
    """Preserve the full block while separating reasoning targets from setup context."""
    if proposal["version"] != SELECTION_VERSION:
        raise SelectionError("unsupported_selection_version", "$.version", "Use selection v4.")
    if proposal["decision"] == "skip":
        if (
            proposal["passage"] is not None
            or proposal["analyses"]
            or proposal["context"]
            or not (proposal["reason"] or "").strip()
        ):
            raise SelectionError(
                "invalid_skip", "$", "Skip needs a reason, a null passage and empty lists."
            )
        return None
    if proposal["passage"] is None or not proposal["analyses"] or proposal["reason"] is not None:
        raise SelectionError(
            "invalid_selection", "$", "Select needs one block, article analyses and a null reason."
        )

    target = document.resolve(proposal["passage"], "$.passage")
    analyses = resolve_analyses(proposal, document, target)
    targets = sorted(
        span for analysis in analyses
        for span in [element["span"] for element in analysis["elements"]] + analysis["reasoning"]
    )
    external_context = [
        document.resolve(span, f"$.context[{index}]")
        for index, span in enumerate(proposal["context"])
    ]
    require_order(external_context, "$.context")
    if any(overlaps(target, context) for context in external_context):
        raise SelectionError("target_context_overlap", "$", "Context overlaps the reasoning range.")

    contexts = sorted(remaining_spans(target, targets) + external_context)
    boundaries = sorted({point for analysis in analyses for point in analysis["span"]})
    contexts = split_at_boundaries(contexts, boundaries)
    # Whitespace or XML-only gaps do not need context records.
    contexts = [span for span in contexts if document.pieces(span, required=False)]
    passages = passage_records(document, targets, "p")
    context = passage_records(document, contexts, "c")
    outer_coordinates = document.coordinates(target)
    case_id = document.source.metadata.get("id") or Path(source["path"]).stem
    packet = {
        "packet_id": packet_id, "case_id": case_id, "case_label": case_label,
        "source": source, "passages": passages, "context": context,
        "analyses": analysis_index(document, analyses, passages, context),
        "selection": {
            "method": method,
            "start_line": outer_coordinates["start_line"],
            "end_line": outer_coordinates["end_line"],
            "source_span": outer_coordinates,
            "notes": proposal["notes"],
        },
    }
    return packet


def write_json(path: Path, value: Any) -> None:
    """Replace JSON atomically so workers cannot read a partial metadata update."""
    text = json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=".json-", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(text)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def batch_directory(path: Path) -> Path:
    """Restrict all batch writes to this experiment's outputs directory."""
    output = path.resolve()
    root = (EXPERIMENT_ROOT / "outputs").resolve()
    if (
        not root.is_relative_to(EXPERIMENT_ROOT.resolve())
        or output == root
        or not output.is_relative_to(root)
    ):
        raise ValueError("Batch directory must be a child of this experiment's outputs/.")
    return output


def assignment_rows(raw: bytes) -> list[dict[str, str]]:
    """Keep CSV order and use each original XML filename stem as its case ID."""
    reader = csv.DictReader(raw.decode("utf-8-sig").splitlines())
    if reader.fieldnames != ["source_path"]:
        raise ValueError("Batch CSV must contain exactly one column: source_path.")
    result, seen, case_ids = [], set(), set()
    for number, row in enumerate(reader, 1):
        name = row.get("source_path")
        if (
            set(row) != {"source_path"} or not isinstance(name, str)
            or not name.strip() or name != name.strip() or name in seen
        ):
            raise ValueError(f"Invalid or duplicate source_path at data row {number}.")
        case_id = Path(name).stem
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", case_id):
            raise ValueError(f"XML filename must provide a safe case ID at data row {number}.")
        if case_id.casefold() in case_ids:
            raise ValueError(f"Duplicate XML filename stem at data row {number}: {case_id}")
        seen.add(name)
        case_ids.add(case_id.casefold())
        result.append({"case_id": case_id, "source_path": name})
    if not result:
        raise ValueError("Batch CSV contains no judgments.")
    return result


def source_file(corpus: Path, name: str) -> Path:
    corpus = corpus.resolve()
    path = (corpus / name).resolve()
    if (
        Path(name).is_absolute() or not path.is_relative_to(corpus)
        or path.suffix.lower() != ".xml" or not path.is_file()
    ):
        raise ValueError(f"Source must resolve to an XML file inside the corpus: {name}")
    return path


def read_batch(output: Path) -> tuple[dict, list[dict[str, str]]]:
    metadata = load_json((output / "batch.json").read_bytes())
    required = ("input_csv", "corpus_root", "builder_version", "code_sha256")
    if not isinstance(metadata, dict) or any(
        not isinstance(metadata.get(key), str) or not metadata[key].strip()
        for key in required
    ):
        raise ValueError("Invalid batch.json; initialize the batch before building.")
    if metadata["builder_version"] != VERSION:
        raise ValueError("Use the builder version recorded for this batch.")
    csv_path = (output / metadata["input_csv"]).resolve()
    if not csv_path.is_relative_to(output / "01_inputs"):
        raise ValueError("Frozen CSV must be inside this batch's 01_inputs/.")
    return metadata, assignment_rows(csv_path.read_bytes())


def verify_code_snapshot(output: Path, metadata: dict) -> None:
    """Ensure the common archive still matches the code executing this batch."""
    path = output / "01_inputs/code.zip"
    if digest(path.read_bytes()) != metadata["code_sha256"]:
        raise ValueError("The batch code archive differs from its recorded fingerprint.")
    with ZipFile(path) as archive:
        expected = {
            path.relative_to(PROJECT_ROOT).as_posix(): path.read_bytes()
            for path in CODE_PATHS
        }
        if set(archive.namelist()) != set(expected) or any(
            archive.read(name) != raw for name, raw in expected.items()
        ):
            raise ValueError("Code changed after batch initialization; start a new batch.")


def preserve_source(raw: bytes, filename: str) -> Path:
    """Keep the original XML name and bytes; refuse an altered existing snapshot."""
    if Path(filename).name != filename or Path(filename).suffix.lower() != ".xml":
        raise ValueError("Source snapshot needs the original XML filename.")
    root = (EXPERIMENT_ROOT / "source_snapshots").resolve()
    if not root.is_relative_to(EXPERIMENT_ROOT.resolve()):
        raise ValueError("Source snapshot directory resolves outside the experiment.")
    root.mkdir(parents=True, exist_ok=True)
    path = root / filename
    try:
        with path.open("xb") as stream:
            stream.write(raw)
    except FileExistsError:
        if path.is_symlink() or path.read_bytes() != raw:
            raise ValueError("Existing source snapshot differs or is a symbolic link.")
    return path


def packet_counts(packet: dict) -> dict[str, int]:
    return {
        "article_analyses": len(packet["analyses"]),
        "element_discussions": sum(len(item["elements"]) for item in packet["analyses"]),
        "target_slices": len(packet["passages"]),
        "context_slices": len(packet["context"]),
    }


def prepare(
    output: Path, metadata: dict, row: dict, case: Path, method: str,
) -> dict:
    """Read existing case inputs and write only a report and a valid candidate."""
    report = {
        "packet_id": row["case_id"], "status": "failed", "mechanical_valid": False,
        "content_review": "not_performed", "errors": [],
        "execution": {"started_at": datetime.now(timezone.utc).isoformat()},
    }
    source = None
    try:
        verify_code_snapshot(output, metadata)
        path = source_file(Path(metadata["corpus_root"]), row["source_path"])
        source_raw = path.read_bytes()
        snapshot = preserve_source(source_raw, path.name)
        source = {
            "path": snapshot.relative_to(PROJECT_ROOT).as_posix(),
            "sha256": digest(source_raw), "representation": "normalized_xml",
            "original_pdf_verified": False,
        }
        proposal = load_json((case / "selection.json").read_bytes())
        schema = load_json((output / "01_inputs/selection.schema.json").read_bytes())
        check_contract(proposal, schema)
        packet = assemble(
            proposal, Document.parse(source_raw), source, row["case_id"],
            row["source_path"], method,
        )
        if packet is None:
            report.update(status="skipped", mechanical_valid=True, reason=proposal["reason"])
        else:
            checked = check_packet(packet, PROJECT_ROOT)
            if checked["valid"]:
                write_json(case / "packet.json", packet)
                report.update(
                    status="candidate_needs_review", mechanical_valid=True,
                    slices_checked=checked["slices_checked"], counts=packet_counts(packet),
                )
            else:
                report["errors"].extend(checked["errors"])
    except SelectionError as error:
        report["errors"].append(error.record)
    except (OSError, UnicodeError, ValueError, ExpatError, BadZipFile) as error:
        report["errors"].append({"code": type(error).__name__, "message": str(error)})
    if report["status"] != "candidate_needs_review" and source is not None:
        # Successful packets already contain this descriptor; failures still need it.
        report["source"] = source
    report["execution"]["finished_at"] = datetime.now(timezone.utc).isoformat()
    write_json(case / "report.json", report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-dir", type=Path, required=True)
    parser.add_argument("--case-id", required=True)
    parser.add_argument(
        "--selection-method", choices=("agent_proposal", "manual"), default="agent_proposal",
    )
    args = parser.parse_args()
    try:
        output = batch_directory(args.batch_dir)
        metadata, rows = read_batch(output)
        row = next((row for row in rows if row["case_id"] == args.case_id), None)
        if row is None:
            raise ValueError("Case ID does not occur in the frozen batch CSV.")
        case = (output / "cases" / args.case_id).resolve()
        if not case.is_relative_to(output) or not case.is_dir():
            raise ValueError("Case directory is missing or resolves outside the batch.")
        if not (case / "request.txt").is_file():
            raise ValueError("The case's assigned request.txt is missing.")
        if any((case / name).exists() for name in ("report.json", "packet.json")):
            raise ValueError("Case was already built; retained outputs cannot be overwritten.")
        report = prepare(output, metadata, row, case, args.selection_method)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps({
        "status": report["status"],
        "report": (case / "report.json").relative_to(PROJECT_ROOT).as_posix(),
    }))
    return 1 if report["status"] == "failed" else 0


