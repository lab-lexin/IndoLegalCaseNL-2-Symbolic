"""Build pending-review packets from saved, source-anchored selection proposals."""

from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import platform
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.parsers.expat import ExpatError
from zipfile import ZIP_DEFLATED, ZipFile

EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
PHASE_ROOT = EXPERIMENT_ROOT.parent
PROJECT_ROOT = PHASE_ROOT.parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PHASE_ROOT / "scripts"))
from reasoning_candidates import Source, read_source
from spo_legal.packets import check_packet


VERSION = "0.4.0"
SCHEMA_PATH = EXPERIMENT_ROOT / "config/selection.schema.json"
INSTRUCTIONS_PATH = EXPERIMENT_ROOT / "SECTIONIZING.md"
DEFAULT_SCOPE = (
    "One continuous legal-reasoning block, including Ad 1 and all examined charges, "
    "through the final element conclusion; exclude the final overall conclusion."
)
CODE_PATHS = [
    Path(__file__),
    PHASE_ROOT / "scripts/reasoning_candidates.py",
    PROJECT_ROOT / "spo_legal/packets.py",
    PROJECT_ROOT / "spo_legal/schema.py",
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
            raise SelectionError("invalid_line", location, "Line numbers start at 1.")

    visit(value, schema, "$")


@dataclass
class Document:
    """Resolve anchors against raw decoded text, retaining original XML sections."""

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
        positions = []
        for name in ("start", "end"):
            anchor = span[name]
            number, quote = anchor["line"], anchor["quote"]
            if number > len(self.lines) or not quote.strip() or len(quote.splitlines()) != 1:
                raise SelectionError("invalid_anchor", location, "Invalid line or quote.")
            line = self.lines[number - 1]
            column = line.find(quote)
            if column < 0:
                raise SelectionError("quote_not_found", location, "Quote differs from source.")
            if line.find(quote, column + 1) >= 0:
                raise SelectionError("ambiguous_quote", location, "Quote repeats on its line.")
            position = self.starts[number - 1] + column
            positions.append(position if name == "start" else position + len(quote))
        start, end = positions
        if (
            start >= end
            or end < start + len(span["start"]["quote"])
            or start > end - len(span["end"]["quote"])
        ):
            raise SelectionError("reversed_span", location, "Span has no forward text.")
        for position in (start, end - 1):
            if not any(a <= position < b for a, b, _ in self.source.sections):
                raise SelectionError("anchor_outside_text", location, "Anchor is XML markup.")
        return start, end

    def coordinates(self, span: tuple[int, int]) -> dict[str, int]:
        start, end = span
        first = bisect.bisect_right(self.starts, start) - 1
        last = bisect.bisect_right(self.starts, end - 1) - 1
        return {
            "start_line": first + 1, "start_column": start - self.starts[first],
            "end_line": last + 1, "end_column": end - self.starts[last],
        }

    def pieces(self, span: tuple[int, int]) -> list[dict[str, Any]]:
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
        if not pieces:
            raise SelectionError("empty_span", "$", "No textual source slices were selected.")
        return pieces


def require_order(spans: list[tuple[int, int]], location: str) -> None:
    for previous, current in zip(spans, spans[1:]):
        if previous[1] > current[0]:
            raise SelectionError("overlap_or_reordering", location, "Spans overlap or reorder text.")


def overlaps(left: tuple[int, int], right: tuple[int, int]) -> bool:
    return left[0] < right[1] and right[0] < left[1]


def passage_records(document: Document, spans: list[tuple[int, int]], prefix: str) -> list[dict]:
    records = [piece for span in spans for piece in document.pieces(span)]
    counts = Counter(record["line"] for record in records)
    seen: Counter[int] = Counter()
    for record in records:
        number = record["line"]
        seen[number] += 1
        suffix = f"_{seen[number]}" if counts[number] > 1 else ""
        record["id"] = f"{prefix}{number}{suffix}"
    return records


def assemble(
    proposal: dict, document: Document, source: dict, packet_id: str,
    case_label: str, scope: str, method: str = "agent_proposal",
) -> tuple[dict | None, dict]:
    """Copy one continuous reasoning range into the existing per-line packet format."""
    if proposal["decision"] == "skip":
        if (
            proposal["passage"] is not None
            or proposal["context"]
            or not (proposal["reason"] or "").strip()
        ):
            raise SelectionError(
                "invalid_skip", "$", "Skip needs a reason, a null passage and no context."
            )
        return None, {}
    if proposal["passage"] is None or proposal["reason"] is not None:
        raise SelectionError(
            "invalid_selection", "$", "Select needs one passage and a null reason."
        )

    target = document.resolve(proposal["passage"], "$.passage")
    contexts = [
        document.resolve(span, f"$.context[{index}]")
        for index, span in enumerate(proposal["context"])
    ]
    require_order(contexts, "$.context")
    if any(overlaps(target, context) for context in contexts):
        raise SelectionError("target_context_overlap", "$", "Context overlaps the reasoning range.")

    passages = passage_records(document, [target], "p")
    context = passage_records(document, contexts, "c")
    case_id = document.source.metadata.get("id") or Path(source["path"]).stem
    provenance = "Manually supplied" if method == "manual" else "Model-proposed"
    packet = {
        "packet_id": packet_id, "case_id": case_id, "case_label": case_label,
        "source": source, "passages": passages, "context": context,
        "selection": {
            "method": method,
            "start_line": passages[0]["line"], "end_line": passages[-1]["line"],
            "notes": [
                f"{provenance} reasoning boundaries; content review pending.",
                f"Declared scope: {scope}",
                *proposal["notes"],
            ],
        },
    }
    resolved = {
        "passage": document.coordinates(target),
        "context": [document.coordinates(span) for span in contexts],
    }
    return packet, resolved


def write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf-8",
    )


def execution_record(raw: bytes) -> dict:
    """Keep execution metadata bounded; credentials and arbitrary config are not inputs."""
    record = load_json(raw)
    fields = {
        "model_requested", "model_reported", "reasoning_effort", "agent_thread_id",
        "started_at", "finished_at", "codex_version", "context_policy",
    }
    if not isinstance(record, dict) or record.keys() - fields:
        raise SelectionError("invalid_execution_record", "$", "Unsupported execution fields.")
    requested = record.get("model_requested")
    if not isinstance(requested, str) or not requested.strip():
        raise SelectionError("invalid_execution_record", "$", "Requested model is required.")
    if any(value is not None and not isinstance(value, str) for value in record.values()):
        raise SelectionError("invalid_execution_record", "$", "Use strings or null values.")
    return record


def preserve_source(raw: bytes) -> Path:
    """Archive source bytes once, by content hash; refuse altered existing snapshots."""
    root = (EXPERIMENT_ROOT / "source_snapshots").resolve()
    if not root.is_relative_to(EXPERIMENT_ROOT.resolve()):
        raise ValueError("Source snapshot directory resolves outside the experiment.")
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{digest(raw)}.xml"
    try:
        with path.open("xb") as stream:
            stream.write(raw)
    except FileExistsError:
        if path.is_symlink() or path.read_bytes() != raw:
            raise ValueError("Existing source snapshot differs or is a symbolic link.")
    return path


def prepare(args: argparse.Namespace, output: Path) -> dict:
    inputs, checks, candidate = [output / name for name in (
        "01_inputs", "02_checks", "03_candidate",
    )]
    for directory in (inputs, checks, candidate):
        directory.mkdir()
    run = {
        "stage": "03_packet_preparation", "builder_version": VERSION,
        "experiment": "codex-luna-sectionizer",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(), "packet_id": args.packet_id,
        "case_label": args.case_label, "scope": args.scope,
        "selection_method": args.selection_method,
        "selection_contract": "packet-selection-v2", "source_name": args.source.name,
        "source": None, "input_hashes": {}, "code_hashes": {},
        "execution_record": None, "worker_request_recorded": False,
        "execution_record_supplied": False,
    }
    report = {
        "status": "failed", "mechanical_valid": False,
        "content_review": "not_performed", "dataset_accepted": False,
        "content_checks_not_performed": [
            "article_association", "reasoning_completeness",
            "first_element_inclusion", "final_element_boundary",
        ],
        "errors": [], "resolved_selection": {}, "packet_check": None,
    }
    packet, proposal, source_hash = None, None, ""
    try:
        for label, path, name in (
            ("instructions", args.instructions, INSTRUCTIONS_PATH.name),
            ("schema", args.selection_schema, SCHEMA_PATH.name),
        ):
            raw = path.read_bytes()
            (inputs / name).write_bytes(raw)
            run["input_hashes"][label] = digest(raw)
        # Keep original paths inside the ZIP, avoiding deep Windows directory paths.
        with ZipFile(inputs / "code.zip", "x", compression=ZIP_DEFLATED) as archive:
            for path in CODE_PATHS:
                relative = path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
                raw = path.read_bytes()
                archive.writestr(relative, raw)
                run["code_hashes"][relative] = digest(raw)
        run["code_archive"] = "01_inputs/code.zip"
        for label, path in (("worker_request", args.request_file),
                            ("execution_record", args.execution_record)):
            if path is None:
                continue
            raw = path.read_bytes()
            name = "request.txt" if label == "worker_request" else "execution.json"
            if label == "execution_record":
                run["execution_record"] = execution_record(raw)
                run["execution_record_supplied"] = True
            else:
                run["worker_request_recorded"] = True
            (inputs / name).write_bytes(raw)
            run["input_hashes"][label] = digest(raw)
        selection_raw = args.selection.read_bytes()
        (inputs / "selection.json").write_bytes(selection_raw)
        run["input_hashes"]["selection"] = digest(selection_raw)
        source_raw = args.source.read_bytes()
        source_hash = digest(source_raw)
        snapshot = preserve_source(source_raw)
        source = {
            "path": snapshot.relative_to(PROJECT_ROOT).as_posix(),
            "sha256": source_hash, "representation": "normalized_xml",
            "original_pdf_verified": False,
        }
        run["source"] = source
        proposal = load_json(selection_raw)
        check_contract(proposal, load_json((inputs / SCHEMA_PATH.name).read_bytes()))
        document = Document.parse(source_raw)
        packet, resolved = assemble(
            proposal, document, source, args.packet_id, args.case_label, args.scope,
            args.selection_method,
        )
        report["resolved_selection"] = resolved
        if packet is None:
            report.update(status="skipped", mechanical_valid=True, reason=proposal["reason"])
        else:
            packet_check = check_packet(packet, PROJECT_ROOT)
            report["packet_check"] = packet_check
            if not packet_check["valid"]:
                raise SelectionError("packet_check_failed", "$", "Source-copy checks failed.")
            write_json(candidate / "packet.json", packet)
            report.update(status="candidate_needs_review", mechanical_valid=True)
    except SelectionError as error:
        report["errors"].append(error.record)
    except (OSError, UnicodeError, ValueError, ExpatError) as error:
        report["errors"].append({"code": type(error).__name__, "message": str(error)})
    run["status"] = report["status"]
    run["finished_at"] = datetime.now(timezone.utc).isoformat()
    write_json(checks / "report.json", report)
    write_json(output / "run.json", run)
    built = packet is not None and report["status"] == "candidate_needs_review"
    row = {
        "packet_id": args.packet_id, "case_label": args.case_label,
        "source_sha256": source_hash, "status": report["status"],
        "source_path": (run["source"] or {}).get("path", ""),
        "packet_path": (candidate / "packet.json").relative_to(PROJECT_ROOT).as_posix()
        if built else "",
        "target_slices": len(packet["passages"]) if built else 0,
        "context_slices": len(packet["context"]) if built else 0,
        "mechanical_valid": report["mechanical_valid"],
        "content_review": report["content_review"], "dataset_accepted": False,
        "worker_request_recorded": run["worker_request_recorded"],
        "execution_record_supplied": run["execution_record_supplied"],
        "reason": report.get("reason") or "; ".join(error["code"] for error in report["errors"]),
    }
    with (output / "cases.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
        writer.writeheader()
        writer.writerow(row)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--packet-id", required=True)
    parser.add_argument("--case-label", required=True)
    parser.add_argument("--scope", default=DEFAULT_SCOPE)
    parser.add_argument("--instructions", type=Path, default=INSTRUCTIONS_PATH)
    parser.add_argument("--selection-schema", type=Path, default=SCHEMA_PATH)
    parser.add_argument("--selection-method", choices=("agent_proposal", "manual"),
                        default="agent_proposal")
    parser.add_argument("--request-file", type=Path)
    parser.add_argument("--execution-record", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_]*", args.packet_id):
        parser.error("--packet-id must use lowercase letters, digits and underscores.")
    if not args.case_label.strip() or not args.scope.strip():
        parser.error("Case label and scope must not be blank.")
    output = args.output_dir.resolve()
    root = (EXPERIMENT_ROOT / "outputs").resolve()
    if not root.is_relative_to(EXPERIMENT_ROOT.resolve()) or not output.is_relative_to(root):
        parser.error("Output must be inside data/indo-law-cleaned/codex-luna-sectionizer/outputs/.")
    if output == root or output.exists():
        parser.error("Choose a new case/run directory; existing outputs are preserved.")
    output.mkdir(parents=True)
    report = prepare(args, output)
    print(json.dumps({
        "status": report["status"], "mechanical_valid": report["mechanical_valid"],
        "content_review": report["content_review"], "dataset_accepted": False,
        "report": str(output / "02_checks/report.json"),
    }, ensure_ascii=False))
    return 1 if report["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
