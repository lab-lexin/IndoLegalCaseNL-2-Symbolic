"""What a model step is, and how a workflow schedules one invocation of it.

A ``Step`` is one kind of model call (Entities, Division, Labels, ...). It knows
its saved stage ID, how to build its request and saved input, and how to consume
the response. A ``Call`` is one scheduled invocation of a step in a workflow plan;
b1 schedules the section-unpacking step once per section, for example.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from typing import Any

from spo_legal.prompts.common import CompiledPrompt
from spo_legal.translation.prompting import compile_prompt
from spo_legal.translation.rendering import input_snapshot, input_text

Consume = Callable[[Any, dict], tuple[dict, dict]]


@dataclass(frozen=True)
class Step:
    stage: str
    prompt_version: str
    snapshot: Callable[[dict], dict]
    prompt: Callable[..., CompiledPrompt]  # (data, *, folder, style)
    consume: Consume | None
    # The five original calls first check the response's ``issues`` field.
    check_issues_first: bool = False
    # Extra counters added to this step's validation.json.
    report_counts: Callable[[dict], dict] | None = None


@dataclass(frozen=True)
class Call:
    stage: str
    step: Step
    consume: Consume | None = None                 # overrides step.consume
    inputs: Callable[[dict], dict] | None = None   # extra fields for the request/snapshot only
    skip_reason: Callable[[dict], str | None] | None = None


def staged_step(
    *,
    stage: str,
    prompt_section: str,
    prompt_version: str,
    response_contract: str,
    response_schema: Callable[[], dict],
    reads: str,
    consume: Consume | None,
    extra_snapshot: Callable[[dict], dict] | None = None,
    extra_text: Callable[[dict], str] | None = None,
    **options: Any,
) -> Step:
    """A step whose request comes from its workflow's prompt.md section."""
    def prompt(data: dict, *, folder: str, style: str) -> CompiledPrompt:
        return compile_prompt(
            folder, prompt_section, data, style=style, version=prompt_version,
            format_input=partial(input_text, reads, extra=extra_text),
            response_schema=response_schema(), response_contract=response_contract,
        )

    return Step(
        stage=stage, prompt_version=prompt_version,
        snapshot=partial(input_snapshot, reads, extra=extra_snapshot),
        prompt=prompt, consume=consume, **options,
    )


def pending_object_count(data: dict) -> dict:
    return {"pending_object_count": len(data["pending_objects"])}
