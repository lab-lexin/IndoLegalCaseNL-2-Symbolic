"""Turn a stopped case into its saved diagnostic, resume decision and translation report.

Diagnostics never include external exception messages, file contents or credentials.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.outcome import no_candidate_report
from spo_legal.errors import InputError
from spo_legal.models.contracts import CompletionFailure
from spo_legal.storage import ArtifactIOError
from spo_legal.translation.interface import TranslationStageError

# Setup problems the user can fix and resume; every other InputError is terminal.
RESUMABLE_INPUT_ERRORS = {
    "missing_api_key", "invalid_endpoint_credential_file",
    "endpoint_credential_file_unavailable",
}
# Model-output failures: terminal experimental outcomes, never retried by resume.
TERMINAL_COMPLETION_FAILURES = {
    "output_limit_reached", "incomplete_model_response",
    "degenerate_whitespace", "degenerate_repetition",
    "degenerate_spo_repetition", "degenerate_reference_pattern",
    "stream_duplicate_json_key", "degenerate_counted_id_cycle",
    "degenerate_long_repetition", "degenerate_sequential_ids",
    "manual_generation_stop",
    "prompt_exceeds_context_no_truncation",
    "prompt_and_output_budget_exceed_context_no_truncation",
}


def failure_diagnostic(exc: Exception, metadata: dict) -> dict[str, Any]:
    """The saved failure category, and the stopped step when a check stopped it."""
    if isinstance(exc, TranslationStageError):
        metadata["stage"] = exc.stage + "_validation"
        return {"category": str(exc), "translation_stage": exc.stage}
    if isinstance(exc, CompletionFailure):
        return exc.diagnostic()
    if isinstance(exc, InputError):
        return {"category": str(exc)}
    diagnostic = {"category": "io_or_processing_failure", "exception_type": type(exc).__name__}
    if isinstance(exc, ArtifactIOError):
        diagnostic["storage"] = exc.details
    pending = metadata["stages"].get(metadata["stage"], {})
    if pending.get("request_state") == "uncertain":
        diagnostic["completion_metadata"] = pending
    return diagnostic


def is_terminal_failure(exc: Exception) -> bool:
    """Invalid model output is terminal; infrastructure failures stay resumable.

    Resuming never silently retries a diagnostic candidate or truncation to obtain
    a better answer.
    """
    if isinstance(exc, InputError):
        return not str(exc).startswith("resume_") and str(exc) not in RESUMABLE_INPUT_ERRORS
    return isinstance(exc, CompletionFailure) and exc.category in TERMINAL_COMPLETION_FAILURES


def mark_running_stages(metadata: dict, status: str) -> None:
    statuses = metadata.get("translation_stage_statuses", {})
    for stage in statuses:
        if statuses[stage] == "running":
            statuses[stage] = status


def interrupted_translation_report(metadata: dict) -> dict:
    return no_candidate_report(metadata["stage"], "interrupted")


def record_failed_translation(metadata: dict, diagnostic: dict) -> None:
    """Add a no-SR report, or note the failing stage on an existing candidate report."""
    if "translation_report" not in metadata:
        metadata["translation_report"] = no_candidate_report(
            diagnostic.get("translation_stage", metadata["stage"]), diagnostic["category"],
        )
    elif "accepted_path" not in metadata["translation_report"]:
        metadata["translation_report"].update(
            failure_stage=metadata["stage"], failure_category=diagnostic["category"],
        )
