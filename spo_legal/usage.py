"""Summarize recorded provider usage without estimating missing counters or prices."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

TOKEN_COUNTERS = {
    "input_tokens": "promptTokenCount",
    "output_tokens": "candidatesTokenCount",
    "cached_input_tokens": "cachedContentTokenCount",
    "thinking_tokens": "thoughtsTokenCount",
    "total_tokens": "totalTokenCount",
}


def _counter(value: Any) -> int | None:
    return value if type(value) is int and value >= 0 else None


def combine_usage(summaries: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Sum known counters; flag incomplete reporting instead of claiming full cost."""
    rows = list(summaries)
    calls = sum(row["model_calls"] for row in rows)
    tokens = {}
    for name in TOKEN_COUNTERS:
        known = [
            row["reported_tokens"][name]
            for row in rows
            if row["model_calls"] and row["reported_tokens"][name] is not None
        ]
        tokens[name] = sum(known) if known else (0 if calls == 0 else None)

    def complete_sum(name: str) -> int | None:
        values = [row[name] for row in rows]
        return None if None in values else sum(values)

    return {
        "model_calls": calls,
        "request_attempts": complete_sum("request_attempts"),
        "unreported_attempts": complete_sum("unreported_attempts"),
        "reported_tokens": tokens,
        "usage_complete": all(row["usage_complete"] for row in rows),
    }


def summarize_usage(stages: dict[str, Any]) -> dict[str, Any]:
    """Read successful and failed stages, including nested completion diagnostics.

    Provider counters describe the response that supplied them. Earlier transport
    attempts may have no token report; count those attempts without inventing usage.
    Cached input and thinking counters are retained, not added to provider totals.
    """
    summaries = {}
    for stage, metadata in stages.items():
        if metadata.get("model_called") is False or metadata.get("provider") == "fixture":
            summaries[stage] = combine_usage([])
            continue
        completion = metadata.get("completion_metadata", metadata)
        usage = completion.get("usage", {})
        tokens = {
            name: _counter(usage.get(provider_name))
            for name, provider_name in TOKEN_COUNTERS.items()
        }
        attempts = metadata.get("attempts", completion.get("attempts"))
        attempt_count = len(attempts) if isinstance(attempts, list) else None
        has_usage = any(value is not None for value in tokens.values())
        unreported = (
            max(0, attempt_count - int(has_usage))
            if attempt_count is not None
            else None
        )
        summaries[stage] = {
            "model_calls": 1,
            "request_attempts": attempt_count,
            "unreported_attempts": unreported,
            "reported_tokens": tokens,
            "usage_complete": attempt_count == 1
            and all(
                tokens[name] is not None
                for name in ("input_tokens", "output_tokens", "total_tokens")
            ),
        }
    return {**combine_usage(summaries.values()), "stages": summaries}
