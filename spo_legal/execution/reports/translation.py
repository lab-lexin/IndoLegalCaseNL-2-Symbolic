"""Count per-case translation outcomes for batch summaries.

Outcome classification itself lives in ``checks/outcome.py``.
"""

from spo_legal.checks.outcome import TRANSLATION_OUTCOMES


def translation_outcome_counts(summary: dict) -> dict[str, int]:
    """Count one row per saved case outcome, excluding pending and active work."""
    counts = dict.fromkeys(TRANSLATION_OUTCOMES, 0)
    rows = summary["cases"]
    if summary.get("interrupted_case"):
        rows = [*rows, summary["interrupted_case"]]
    for row in rows:
        outcome = (row.get("translation_report") or {}).get("outcome")
        if outcome is not None:  # older runs keep their own outcome names
            counts[outcome] = counts.get(outcome, 0) + 1
    return counts
