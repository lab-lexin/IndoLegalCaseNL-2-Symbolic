"""After acceptance: reconstruct from the SR alone, then optionally judge."""

from __future__ import annotations

from spo_legal.reconstruction.procedure import reconstruct


def run_downstream(
    representation,
    packet,
    recorder,
    calls,
    *,
    translation_only,
    judge_configuration,
):
    """Reconstruct from SR alone; only the judge receives the original text."""
    if not translation_only:
        if judge_configuration is not None:
            from spo_legal.evaluation.units import source_elements
            from spo_legal.evaluation.procedure import judge_pair

            # Validate the original selection before spending on reconstruction.
            # Only the judge receives this text; reconstruct() receives the SR alone.
            evaluation_source = source_elements(packet, representation)
        reconstruction = reconstruct(representation, recorder=recorder, calls=calls)
        if judge_configuration is not None:
            judge_pair(evaluation_source, reconstruction,
                       judge=judge_configuration, recorder=recorder)
