"""One reusable reconstruction evaluation through shared recorded calls."""

from __future__ import annotations

from time import monotonic

from spo_legal.errors import InputError
from spo_legal.models.calls import RecordedCalls
from spo_legal.artifacts.layout import stage_file
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.evaluation.prompts import compile_reconstruction_judge
from spo_legal.evaluation.schema import overall_verdict, parse_judgment

EVALUATION_STAGE = "evaluation_reconstruction"


def evaluate_reconstruction(*, source_text: str, candidate_text: str,
                            recorder: RunRecorder, calls: RecordedCalls,
                            expected_template_sha256: str | None = None) -> dict:
    """Return an accepted judgment; retain raw responses when validation fails."""
    started = monotonic()
    prompt = compile_reconstruction_judge(source_text=source_text, candidate_text=candidate_text)
    if expected_template_sha256 is not None and prompt.template_sha256 != expected_template_sha256:
        raise InputError("evaluation_prompt_changed_after_configuration")
    recorder.metadata["evaluation"] = {"status": "running", "method": "reconstruction"}
    recorder.save_input(EVALUATION_STAGE, {"source_text": source_text, "candidate_text": candidate_text})
    raw = calls.generate(EVALUATION_STAGE, prompt, output_mode="schema")
    judgment, validation = parse_judgment(raw, source_text=source_text, candidate_text=candidate_text)
    write_json(recorder.artifact(EVALUATION_STAGE, "validation.json"), validation)
    if not validation["valid"]:
        raise InputError("invalid_evaluation_response")
    write_json(recorder.artifact(EVALUATION_STAGE, "judgment.json"), judgment)
    recorder.metadata["artifacts"].update({
        "evaluation_judgment": stage_file(EVALUATION_STAGE, "judgment.json"),
        "evaluation_validation": stage_file(EVALUATION_STAGE, "validation.json"),
    })
    result = {"status": "completed", "method": "reconstruction",
              "completeness": judgment["completeness"], "support": judgment["support"],
              "overall": overall_verdict(judgment),
              "elapsed_seconds": round(monotonic() - started, 3)}
    recorder.metadata["evaluation"] = result
    recorder.metadata["semantic_fidelity_assessed"] = True
    recorder.metadata["semantic_evaluator"] = "llm_not_human_verified"
    recorder.save()
    return result
