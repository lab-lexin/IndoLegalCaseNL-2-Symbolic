"""Configure and record Jev's native Decisions request without a chat-model wrapper."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.config_values import choose, fingerprint, project_path, require_fields
from spo_legal.errors import InputError
from spo_legal.models.adapters.openrouter.decisions import OpenRouterDecisions
from spo_legal.models.adapters.openrouter.settings import model_name
from spo_legal.models.contracts import CompletionFailure
from spo_legal.storage import atomic_write
from spo_legal.checks.evaluation.jev_answers import VALIDATION_VERSION, parse_answers
from spo_legal.evaluation.jev.questions import QUESTION_VERSION, compile_questions, question_resources
from spo_legal.evaluation.results import summarize_units
from spo_legal.evaluation.units import HEADING_MATCH


LONG_CONTEXT_BYTES = 32_000
# Requests are kept under this size by splitting an element's questions over several
# requests with the same state, so no element falls into TypeSafe's less accurate
# long-context mode (> ~32,000 bytes). Each question carries its own task and target,
# so a split changes request size, not what is asked. The Decisions docs do not state
# that questions in one request are answered independently; it was checked by
# re-judging a saved Jev v7 run (smoke-jev-split: split 95.7% same label, unsplit
# re-run 95.9%), not assumed.
REQUEST_BYTE_TARGET = 31_000
QUESTION_SPLIT = f"split_questions_over_{REQUEST_BYTE_TARGET}_request_bytes"


@dataclass(frozen=True)
class JevJudge:
    runtime: OpenRouterDecisions
    template_sha256: str

    def _chunks(self, payload: dict, mapping: list[dict]) -> list[tuple[dict, list[dict]]]:
        """Greedy, order-preserving split of one element's questions by encoded size."""
        size = lambda questions: len(json.dumps(
            self.runtime.prepare(state=payload["state"], questions=questions),
            ensure_ascii=False, allow_nan=False).encode("utf-8"))
        if size(payload["questions"]) <= REQUEST_BYTE_TARGET:
            return [(payload, mapping)]
        chunks, current = [], []
        for item in mapping:
            trial = current + [item]
            if current and size({m["question_id"]: payload["questions"][m["question_id"]] for m in trial}) > REQUEST_BYTE_TARGET:
                chunks.append(current)
                trial = [item]
            current = trial
        chunks.append(current)
        return [({"state": payload["state"],
                  "questions": {m["question_id"]: payload["questions"][m["question_id"]] for m in chunk}},
                 chunk) for chunk in chunks]

    def assess(
        self, pairs: list[dict], *, recorder: RunRecorder, stage: str,
    ) -> tuple[list[dict] | None, dict]:
        """One or more recorded Decisions requests per element, in order; stop at the first failure."""
        payloads, template_hash = compile_questions(pairs)
        if template_hash != self.template_sha256:
            raise InputError("evaluation_prompt_changed_after_configuration")
        recorder.artifact(stage, "rubric.txt").write_text(
            payloads[0][0]["state"]["rules"], encoding="utf-8",
        )
        self.runtime.configure()
        recorder.metadata["evaluation_models"] = {"judge": self.runtime.model}
        judgments, reports = [], []
        for index, (pair, (payload, mapping)) in enumerate(zip(pairs, payloads), start=1):
            element_stage = f"{stage}_{index:04d}"
            chunks = self._chunks(payload, mapping)
            if len(chunks) == 1:
                response = self._request(payload, mapping, recorder=recorder, stage=element_stage,
                                         template_hash=template_hash)
            else:
                answers = {}
                for part, (chunk_payload, chunk_mapping) in enumerate(chunks, start=1):
                    part_response = self._request(
                        chunk_payload, chunk_mapping, recorder=recorder,
                        stage=f"{element_stage}_part{part:02d}", template_hash=template_hash)
                    part_answers = part_response.get("answers")
                    if not isinstance(part_answers, dict):
                        part_answers = {}
                    answers.update(part_answers)
                write_json(recorder.artifact(element_stage, "question_mapping.json"), mapping)
                write_json(recorder.artifact(element_stage, "parts.json"), {
                    "parts": len(chunks), "split": QUESTION_SPLIT,
                    "question_ids": [[m["question_id"] for m in chunk] for _, chunk in chunks]})
                response = {"answers": answers}
            result, report = parse_answers(response, pairs=[pair], mapping=mapping)
            report = {"element_id": pair["element_id"], **report}
            write_json(recorder.artifact(element_stage, "validation.json"), report)
            reports.append(report)
            if result is None:
                break
            # Every passage was judged (v10). Title lines stay labelled so completeness
            # can be reported with and without them; the label never changes a verdict.
            heads = list(pair.get("heading_passage_ids", []))
            for item in result[0]["source_assessments"]:
                item["heading"] = item["id"] in heads
            result[0]["heading_passage_ids"] = heads
            judgments.append(summarize_units(result[0]))
        valid = len(judgments) == len(pairs) and all(item["valid"] for item in reports)
        summary = {"valid": valid, "validation_version": VALIDATION_VERSION,
                   "interpretation_verified": False, "reason_available": False,
                   "requests_planned": len(pairs), "requests_validated": len(reports),
                   "elements": reports}
        return (judgments if valid else None), summary

    def _request(self, payload: dict, mapping: list[dict], *, recorder: RunRecorder,
                 stage: str, template_hash: str) -> dict:
        body = self.runtime.prepare(**payload)
        encoded = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        atomic_write(recorder.artifact(stage, "request.json"), encoded)
        write_json(recorder.artifact(stage, "questions.json"), payload["questions"])
        write_json(recorder.artifact(stage, "question_mapping.json"), mapping)
        planned = {
            "version": QUESTION_VERSION, "template_sha256": template_hash,
            "response_contract": VALIDATION_VERSION, "question_count": len(mapping),
            "request_bytes": len(encoded),
            # TypeSafe: requests over about 32,000 bytes of text use the less accurate long-context mode.
            "long_context_expected": len(encoded) > LONG_CONTEXT_BYTES,
            "request_sha256": hashlib.sha256(encoded).hexdigest(),
        }
        recorder.metadata["prompts"][stage] = planned
        # Persist submission intent before the request. Interruptions remain auditable.
        recorder.metadata["stages"][stage] = {
            **planned, "provider": "openrouter", "model_called": True,
            "request_state": "uncertain", "submission_confirmed": False,
        }
        write_json(recorder.artifact(stage, "metadata.json"), recorder.metadata["stages"][stage])
        recorder.save()
        try:
            response, metadata = self.runtime.decide(
                body, artifact_dir=recorder.artifact(stage, "response.json").parent,
            )
        except CompletionFailure as error:
            recorder.metadata["stages"][stage] = {
                **planned, **error.diagnostic(),
                "provider": "openrouter", "model_called": True,
            }
            write_json(recorder.artifact(stage, "metadata.json"), recorder.metadata["stages"][stage])
            recorder.save()
            raise
        recorder.metadata["stages"][stage] = {**planned, **metadata}
        write_json(recorder.artifact(stage, "metadata.json"), recorder.metadata["stages"][stage])
        recorder.save()
        return response


def configure(value: dict, *, root: Path, env_file: Path | None) -> tuple[JevJudge, dict]:
    """No generation controls, thresholds, fallback judge or model calls at configuration."""
    style = choose(value.get("style", "granular"), ("granular",))
    model = require_fields(value["model"], required={"provider", "name", "connection_config"},
                           optional={"request_timeout_seconds"})
    choose(model["provider"], ("openrouter",))
    name = model_name(model["name"])
    # Versioned Decisions models only: TypeSafe Jev or Perplexity Decider.
    if not re.fullmatch(r"typesafe/jev-[0-9]+\.[0-9]+(?:-[0-9]{8})?"
                        r"|perplexity/pplx-decider-v[0-9]+\.[0-9]+(?:-[0-9]{8})?(?::free)?", name):
        raise InputError("jev_backend_requires_versioned_decision_model")
    connection = project_path(model["connection_config"], root)
    runtime = OpenRouterDecisions(connection, env_file=env_file, model=name,
                                  timeout=model.get("request_timeout_seconds", 600))
    _, _, template_hash = question_resources()
    record = {
        "method": "reconstruction", "style": style, "prompt_version": QUESTION_VERSION,
        "provider": "openrouter", "model": name,
        "assessment_scope": "within_element", "assessment_mode": "defect_detection",
        "call_scope": "per_element", "model_calls_per_case": "one_or_more_per_element",
        "question_split": QUESTION_SPLIT,
        "input_contract": "element_passages_sentences_v3",
        "heading_policy": "all_passages_judged_title_lines_labelled",
        "heading_match": HEADING_MATCH,
        "template_sha256": template_hash, "validation_version": VALIDATION_VERSION,
        "connection": fingerprint(connection), "request_policy": runtime.request_policy,
        "reason_available": False, "confidence_policy": "record_only_no_threshold",
    }
    return JevJudge(runtime, template_hash), record
