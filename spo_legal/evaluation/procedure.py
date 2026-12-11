"""Judge a selected document once and retain separate element/unit reports."""

from __future__ import annotations

import hashlib
import json
from time import monotonic

from spo_legal.errors import InputError
from spo_legal.artifacts.layout import stage_file
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.evaluation.configuration import JudgeConfiguration
from spo_legal.checks.evaluation.pairs import validate_pairs
from spo_legal.evaluation.units import align_reconstruction
from spo_legal.evaluation.results import combine_verdicts, overall
from spo_legal.representation.schema import read_json

EVALUATION_STAGE = "evaluation_reconstruction"


def _text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def judge_pair(source: list[dict], candidate_text: str | None = None, *,
               judge: JudgeConfiguration, recorder: RunRecorder) -> dict:
    """Judge explicit element pairs, or align a newly saved reconstruction sidecar."""
    if candidate_text is not None:
        reconstruction = read_json(recorder.directory / stage_file("final", "reconstruction.json"))
        rendered = "\n\n".join("\n".join(unit["text"] for unit in block["sentences"])
                               for block in reconstruction["blocks"])
        if rendered != candidate_text:
            raise InputError("evaluation_candidate_sidecar_mismatch")
        pairs = align_reconstruction(source, reconstruction)
    else:
        pairs = validate_pairs(source)
    started = monotonic()
    recorder.metadata["evaluation_protocol"] = judge.record
    recorder.metadata["evaluation_inputs"] = {
        "source_sha256": _text_hash(json.dumps(
            [{"element_id": pair["element_id"], "source_passages": pair["source_passages"]} for pair in pairs],
            ensure_ascii=False, sort_keys=True,
        )),
        "candidate_sha256": _text_hash(json.dumps(
            [{"element_id": pair["element_id"], "candidate_sentences": pair["candidate_sentences"]} for pair in pairs],
            ensure_ascii=False, sort_keys=True,
        )),
    }
    try:
        return evaluate_reconstruction(
            pairs=pairs, recorder=recorder, judge=judge,
        )
    except (Exception, KeyboardInterrupt):
        recorder.metadata["evaluation"] = {
            **recorder.metadata.get("evaluation", {}),
            "status": "failed", "method": "reconstruction",
            "elapsed_seconds": round(monotonic() - started, 3),
        }
        recorder.save()
        raise


def evaluate_reconstruction(*, pairs: list[dict], recorder: RunRecorder,
                            judge: JudgeConfiguration) -> dict:
    """The backend sets the call scope; assessment and evidence stay scoped to each element."""
    pairs = validate_pairs(pairs)
    style = judge.record["style"]
    started = monotonic()
    rows = [{"element_id": pair["element_id"], "status": "not_run",
             "source_unit_count": len(pair["source_passages"]),
             "candidate_unit_count": len(pair["candidate_sentences"])} for pair in pairs]
    state = {"status": "running", "method": "reconstruction", "style": style,
             "backend": judge.record["backend"],
             "call_scope": judge.record["call_scope"], "elements": rows}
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

        # llm: slices of one response. jev: these folders also hold each element's own request.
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
