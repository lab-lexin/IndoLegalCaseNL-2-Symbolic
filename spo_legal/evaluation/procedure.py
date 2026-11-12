"""Judge each element separately and keep every call, failure and unit inventory."""

from __future__ import annotations

from time import monotonic

from spo_legal.errors import InputError
from spo_legal.models.calls import RecordedCalls
from spo_legal.artifacts.layout import stage_file
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.evaluation.prompts import compile_reconstruction_judge
from spo_legal.evaluation.inputs import validate_pairs
from spo_legal.evaluation.contracts import combine_verdicts, overall, parse_element_judgment

EVALUATION_STAGE = "evaluation_reconstruction"


def evaluate_reconstruction(*, pairs: list[dict], recorder: RunRecorder,
                            calls: RecordedCalls, style: str = "binary",
                            expected_template_sha256: str | None = None) -> dict:
    """One call per element, never per passage/sentence or across elements."""
    pairs = validate_pairs(pairs)
    started = monotonic()
    rows = [{"element_id": pair["element_id"], "status": "not_run",
             "source_unit_count": len(pair["source_passages"]),
             "candidate_unit_count": len(pair["candidate_sentences"])} for pair in pairs]
    state = {"status": "running", "method": "reconstruction", "style": style, "elements": rows}
    recorder.metadata["evaluation"] = state
    root = recorder.artifact(EVALUATION_STAGE, "input.json")
    write_json(root, {"style": style, "elements": pairs})

    def save() -> None:
        write_json(recorder.artifact(EVALUATION_STAGE, "elements.json"), state)
        recorder.save()

    save()
    for index, pair in enumerate(pairs):
        stage = f"{EVALUATION_STAGE}_{index + 1:04d}"
        row = rows[index]
        row.update(status="running", stage=stage)
        save()
        try:
            prompt = compile_reconstruction_judge(pair=pair, style=style)
            if expected_template_sha256 is not None and prompt.template_sha256 != expected_template_sha256:
                raise InputError("evaluation_prompt_changed_after_configuration")
            recorder.save_input(stage, pair)
            raw = calls.generate(stage, prompt, output_mode="schema")
            judgment, validation = parse_element_judgment(raw, pair=pair, style=style)
            write_json(recorder.artifact(stage, "validation.json"), validation)
            if not validation["valid"]:
                raise InputError("invalid_element_evaluation_response")
            write_json(recorder.artifact(stage, "judgment.json"), judgment)
            row.update(
                status="completed", completeness=judgment["completeness"],
                support=judgment["support"], overall=judgment["overall"],
                judgment=stage_file(stage, "judgment.json"),
            )
            if "unit_summary" in judgment:
                row["unit_summary"] = judgment["unit_summary"]
        except BaseException:
            row["status"] = "failed"
            state["status"] = "failed"
            save()
            raise
        save()
    for dimension in ("completeness", "support"):
        state[dimension] = combine_verdicts(
            [row[dimension] for row in rows], strict=style == "binary",
        )
    state.update(status="completed", overall=overall(state),
                 elapsed_seconds=round(monotonic() - started, 3))
    write_json(recorder.artifact(EVALUATION_STAGE, "judgment.json"), state)
    recorder.metadata["artifacts"].update(
        evaluation_judgment=stage_file(EVALUATION_STAGE, "judgment.json"),
        evaluation_elements=stage_file(EVALUATION_STAGE, "elements.json"),
    )
    recorder.metadata["semantic_fidelity_assessed"] = True
    recorder.metadata["semantic_evaluator"] = "llm_not_human_verified"
    save()
    return state
