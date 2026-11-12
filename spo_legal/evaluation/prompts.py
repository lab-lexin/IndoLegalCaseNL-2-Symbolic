"""Compile source-versus-reconstruction instructions without running a model."""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.prompts.common import CompiledPrompt, json_block, load_template
from spo_legal.evaluation.schema import JUDGMENT_SCHEMA

RECONSTRUCTION_JUDGE_PROMPT_VERSION = "0.1"
RECONSTRUCTION_JUDGE_RESPONSE_CONTRACT = "reconstruction_judgment_v0.1"


def compile_reconstruction_judge(
    *, source_text: str, candidate_text: str
) -> CompiledPrompt:
    """Keep the full original selection and reconstruction as separate input fields.

    The caller supplies text with any section headings already included. Empty
    candidate text is permitted so a missing reconstruction cannot escape review.
    Neither text is rewritten, sliced, or supplied to the verbalizer here.
    """
    if not isinstance(source_text, str) or not source_text.strip():
        raise InputError("evaluation_source_text_required")
    if not isinstance(candidate_text, str):
        raise InputError("evaluation_candidate_text_must_be_string")

    instructions, template_hash = load_template(
        __package__, "reconstruction_judge.md"
    )
    payload = {
        "source_text": source_text,
        "candidate_text": candidate_text,
    }
    return CompiledPrompt(
        instructions=instructions,
        user_payload="# Evaluation input\n\n" + json_block(payload) + "\n",
        version=RECONSTRUCTION_JUDGE_PROMPT_VERSION,
        template_sha256=template_hash,
        style="zero-shot",
        response_contract=RECONSTRUCTION_JUDGE_RESPONSE_CONTRACT,
        response_schema=JUDGMENT_SCHEMA,
    )
