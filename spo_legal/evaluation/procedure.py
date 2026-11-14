"""Judge a selected document once and retain separate element/unit reports."""

from __future__ import annotations

from time import monotonic

from spo_legal.errors import InputError
from spo_legal.artifacts.layout import stage_file
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.evaluation.configuration import JudgeConfiguration
from spo_legal.evaluation.inputs import validate_pairs
from spo_legal.evaluation.results import combine_verdicts, overall

EVALUATION_STAGE = "evaluation_reconstruction"


def evaluate_reconstruction(*, pairs: list[dict], recorder: RunRecorder,
                            judge: JudgeConfiguration) -> dict:
    """One call per case; assessment and evidence stay scoped to each element."""
    pairs = validate_pairs(pairs)
    style = judge.record["style"]
    started = monotonic()
    rows = [{"element_id": pair["element_id"], "status": "not_run",
             "source_unit_count": len(pair["source_passages"]),
             "candidate_unit_count": len(pair["candidate_sentences"])} for pair in pairs]
    state = {"status": "running", "method": "reconstruction", "style": style,
             "backend": judge.record["backend"],
             "call_scope": "whole_selected_document", "elements": rows}
    recorder.metadata["evaluation"] = state
    recorder.save_input(EVALUATION_STAGE, {"elements": pairs})

    def save() -> None:
        write_json(recorder.artifact(EVALUATION_STAGE, "elements.json"), state)
        recorder.save()

    save()
    try:
        for row in rows:
            row.update(status="running", stage=EVALUATION_STAGE)
        save()
        judgments, validation = judge.backend.assess(pairs, recorder=recorder, stage=EVALUATION_STAGE)
        write_json(recorder.artifact(EVALUATION_STAGE, "validation.json"), validation)
        if not validation["valid"]:
            raise InputError("invalid_document_evaluation_response")

        # These folders contain slices of the one response, not separate requests.
        for index, (row, judgment) in enumerate(zip(rows, judgments)):
            element_stage = f"{EVALUATION_STAGE}_{index + 1:04d}"
            write_json(recorder.artifact(element_stage, "judgment.json"), judgment)
            row.update(
                status="completed", completeness=judgment["completeness"],
                support=judgment["support"], overall=judgment["overall"],
                judgment=stage_file(element_stage, "judgment.json"),
            )
            if "unit_summary" in judgment:
                row["unit_summary"] = judgment["unit_summary"]
    except BaseException:
        for row in rows:
            if row["status"] == "running":
                row["status"] = "failed"
        state["status"] = "failed"
        save()
        raise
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
    recorder.metadata["semantic_evaluator"] = judge.record["backend"] + "_not_human_verified"
    save()
    return state
