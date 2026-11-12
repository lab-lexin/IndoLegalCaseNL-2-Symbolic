"""Build stable case summary rows; scheduling remains in runners/batch.py."""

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
        "translation_outcome": result.translation_outcome,
        "reconstruction_outcome": run.get("reconstruction_outcome"),
        "requested_models": run.get("requested_models"),
        "failure_category": result.failure_category,
        "corrections": run["corrections"],
        "accepted_representation": run["validation"]["accepted_representation"],
        "candidate_representation": run.get("artifacts", {}).get("candidate_representation"),
        "artifacts": run.get("artifacts", {}),
        "usage": run.get("usage") or summarize_usage(run.get("stages", {})),
    }
    return row
