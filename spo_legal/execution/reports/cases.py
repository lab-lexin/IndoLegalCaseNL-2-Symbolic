"""Build summary rows from recorded translation and evaluation cases."""

import math

from spo_legal.evaluation.procedure import EVALUATION_STAGE
from spo_legal.execution.reports.usage import summarize_usage


def case_summary_row(entry, result, run: dict, run_path: str) -> dict:
    row = {
        "packet_id": entry["packet_id"],
        "case_label": entry.get("case_label")
        or entry.get("case_id")
        or entry["packet_id"],
        "run_path": run_path,
        "status": result.status,
        "mode": run.get("mode"),
        "translation_system": run.get("translation_system"),
        "schema_version": run.get("schema_version"),
        "translation_report": run.get("translation_report"),
        "reconstruction_outcome": run.get("reconstruction_outcome"),
        "requested_models": run.get("requested_models"),
        "failure_category": result.failure_category,
        "accepted_representation": run["validation"]["accepted_representation"],
        "candidate_representation": run.get("artifacts", {}).get("candidate_representation"),
        "artifacts": run.get("artifacts", {}),
        "usage": run.get("usage") or summarize_usage(run.get("stages", {})),
    }
    return row


def evaluation_row(identifier: str, run: dict, *, run_path: str) -> dict:
    """Keep missing dependencies and technical failures outside semantic verdict counts."""
    value = run.get("evaluation", {"status": "skipped", "reason": "candidate_unavailable"})
    usage = summarize_usage({name: value for name, value in run.get("stages", {}).items()
                             if name.startswith(EVALUATION_STAGE)})
    stages = [metadata.get("completion_metadata", metadata)
              for name, metadata in run.get("stages", {}).items() if name.startswith(EVALUATION_STAGE)]
    costs = [
        item["usage"].get("cost") if isinstance(item.get("usage"), dict) else None
        for item in stages
    ]
    known_costs = [
        cost for cost in costs
        if type(cost) in (int, float) and math.isfinite(cost) and cost >= 0
    ]
    return {"evaluation_id": identifier, **value, "run_path": run_path,
            "protocol_sha256": run.get("evaluation_protocol", {}).get("protocol_sha256"),
            **run.get("evaluation_inputs", {}), "usage": usage,
            "reported_cost_usd": sum(known_costs) if known_costs else None,
            "cost_reporting_complete": bool(stages) and len(known_costs) == len(stages)
            and usage["request_attempts"] == len(stages),
            "failure_category": run.get("failure", {}).get("category")}
