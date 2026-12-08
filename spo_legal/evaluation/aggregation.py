"""Deterministic evaluation counts and reports, independent of model execution."""

from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path
from uuid import uuid4

from spo_legal.errors import InputError
from spo_legal.artifacts.recorder import write_json
from spo_legal.execution.reports.usage import combine_usage
from spo_legal.evaluation.results import overall as overall_verdict


def aggregate_evaluations(rows: list[dict]) -> dict:
    """One row per selected pair, including failures and unstarted dependencies."""
    identifiers = [row["evaluation_id"] for row in rows]
    if len(set(identifiers)) != len(identifiers):
        raise InputError("duplicate_evaluation_id")
    statuses = {name: 0 for name in ("completed", "failed", "skipped", "not_run", "running")}
    counts = {name: {v: 0 for v in ("pass", "fail", "uncertain")}
              for name in ("completeness", "support", "overall")}
    if any(row.get("style") in {"partial", "granular"} for row in rows):
        for values in counts.values():
            values["partial"] = 0
    usages = []
    for row in rows:
        status = row["status"]
        if status not in statuses:
            raise InputError("invalid_evaluation_status")
        statuses[status] += 1
        if row.get("usage") is not None:
            usages.append(row["usage"])
        if status == "completed":
            for dimension in counts:
                verdict = row.get(dimension)
                if not isinstance(verdict, str) or verdict not in counts[dimension]:
                    raise InputError("invalid_aggregate_verdict")
                counts[dimension][verdict] += 1
            if row["overall"] != overall_verdict(row):
                raise InputError("inconsistent_aggregate_verdict")

    def rate(numerator: int, denominator: int) -> dict:
        return {"numerator": numerator, "denominator": denominator,
                "rate": numerator / denominator if denominator else None}

    valid = statuses["completed"]
    element_rows = [element for row in rows for element in row.get("elements", [])]
    if any(not isinstance(item.get("status"), str) or item["status"] not in statuses for item in element_rows):
        raise InputError("invalid_element_evaluation_status")
    element_counts = {dimension: {value: 0 for value in ("pass", "partial", "fail", "uncertain")}
                      for dimension in ("completeness", "support", "overall")}
    element_statuses = {name: sum(item["status"] == name for item in element_rows) for name in statuses}
    granular_units = {}
    sides = ["source", "candidate"]
    if any("source_excluding_headings" in item.get("unit_summary", {}) for item in element_rows):
        sides.append("source_excluding_headings")  # Jev v10: completeness without title lines
    for side in sides:
        totals = {value: 0 for value in ("pass", "partial", "fail", "uncertain", "not_applicable")}
        for element in element_rows:
            summary = element.get("unit_summary", {}).get(side)
            if summary:
                for value in totals:
                    totals[value] += summary["counts"][value]
        assessed = sum(totals.values()) - totals["not_applicable"]
        granular_units[side] = {
            "available": any("unit_summary" in item for item in element_rows),
            "counts": totals, "assessed_substantive_units": assessed,
            "planned_units": (sum(item.get(side + "_unit_count", 0) for item in element_rows)
                              if side in ("source", "candidate") else None),
            "fully_preserved_or_supported_rate": rate(totals["pass"], assessed),
            "partial_weight": None,
        }
    for element in element_rows:
        if element["status"] == "completed":
            for dimension in element_counts:
                element_counts[dimension][element[dimension]] += 1
    costs = [row["reported_cost_usd"] for row in rows if row.get("reported_cost_usd") is not None]
    called = [row for row in rows if (row.get("usage") or {}).get("model_calls", 0)]
    return {
        "selected": len(rows), "execution_counts": statuses, "verdict_counts": counts,
        "coverage": rate(valid, len(rows)),
        "pass_rates": {name: rate(values["pass"], valid) for name, values in counts.items()},
        "uncertain_rates": {name: rate(values["uncertain"], valid) for name, values in counts.items()},
        "partial_rates": {name: rate(values.get("partial", 0), valid) for name, values in counts.items()},
        "elements": {"execution_counts": element_statuses, "verdict_counts": element_counts,
                     "pass_rates": {key: rate(values["pass"], element_statuses["completed"])
                                    for key, values in element_counts.items()}},
        "granular_units": granular_units,
        "selected_input_acceptance": rate(counts["overall"]["pass"], len(rows)),
        "usage": combine_usage(usages),
        "cost": {"reported_usd": sum(costs) if costs else None,
                 "cases_with_reported_cost": len(costs), "cases_with_judge_calls": len(called),
                 "reporting_complete": bool(called) and all(row.get("cost_reporting_complete", False) for row in called)},
        "interpretation_verified": False,
    }


def save_evaluation_reports(directory: Path, rows: list[dict], *, protocol: dict) -> dict:
    """Regenerate reports from ordered case rows within one frozen protocol."""
    if any((row["status"] == "completed" or any(
               item.get("status") == "completed" for item in row.get("elements", [])
           ))
           and row.get("protocol_sha256") != protocol["protocol_sha256"] for row in rows):
        raise InputError("mixed_evaluation_protocols")
    if any(row.get("style") is not None and row["style"] != protocol.get("style", "binary") for row in rows):
        raise InputError("mixed_evaluation_styles")
    if any(row.get("backend") is not None and row["backend"] != protocol.get("backend", "llm") for row in rows):
        raise InputError("mixed_evaluation_backends")
    summary = {"protocol": protocol, **aggregate_evaluations(rows)}
    write_json(directory / "evaluation_records.json", {"protocol": protocol, "cases": rows})
    write_json(directory / "evaluation_summary.json", summary)
    element_table = [
        {"evaluation_id": row["evaluation_id"], "style": row.get("style"), "backend": row.get("backend"), **element}
        for row in rows for element in row.get("elements", [])
    ]
    fields = ["evaluation_id", "status", "backend", "style", "completeness", "support", "overall",
              "failure_category", "run_path", "source_sha256", "candidate_sha256", "protocol_sha256",
              "reported_cost_usd", "cost_reporting_complete"]
    tables = [
        ("evaluation_cases.csv", fields, rows),
        ("evaluation_elements.csv", ["evaluation_id", "element_id", "backend", "style", "status",
          "completeness", "support", "overall", "source_unit_count", "candidate_unit_count", "judgment"], element_table),
    ]
    for filename, columns, records in tables:
        output = io.StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
        path = directory / filename
        temporary = path.with_name(path.name + "." + uuid4().hex + ".tmp")
        try:
            temporary.write_text(output.getvalue(), encoding="utf-8", newline="")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    return summary


def reaggregate_evaluation(directory: Path) -> dict:
    """Rebuild summaries from retained records without any model calls."""
    try:
        record = json.loads((directory / "evaluation_records.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        raise InputError("evaluation_records_unavailable") from None
    return save_evaluation_reports(directory, record["cases"], protocol=record["protocol"])
