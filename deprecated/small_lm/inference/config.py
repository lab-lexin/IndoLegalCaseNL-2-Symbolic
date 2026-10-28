"""Compatibility profile/request helpers for the retained standalone diagnostic runner."""

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any

from ...serving.config import (
    DEFAULT_WORKSPACE as DEFAULT_WORKSPACE,
)
from ...serving.config import (
    keys,
    number,
)
from ...serving.config import (
    launch_command as launch_command,
)
from ...serving.config import (
    load_profile as load_serving_profile,
)
from ...serving.config import (
    model_snapshot_path as model_snapshot_path,
)
from ...serving.config import (
    require_cached_model as require_cached_model,
)
from ...serving.records import EngineError

DEFAULT_PROFILE = Path(__file__).parent / "profiles" / "qwen35_4b.json"


def load_profile(path: Path) -> dict[str, Any]:
    profile = load_serving_profile(path)
    if profile["format_version"] != 1:
        raise EngineError("diagnostic_runner_requires_legacy_generation_profile")
    generation = profile["generation"]
    keys(generation, {"thinking", "max_tokens", "seed"})
    if type(generation["thinking"]) is not bool:
        raise EngineError("explicit_thinking_boolean_required")
    number(
        generation["max_tokens"],
        1,
        profile["server"]["max_model_len"] - 1,
        integer=True,
    )
    number(generation["seed"], 0, 2**31 - 1, integer=True)
    keys(profile["sampling"], {"thinking", "non_thinking"})
    for sampling in profile["sampling"].values():
        validate_sampling(sampling)
    keys(profile["request"], {"timeout_seconds", "idle_timeout_seconds"})
    for value in profile["request"].values():
        number(value, 1, 86400, integer=True)
    return profile


def validate_sampling(sampling: dict[str, Any]) -> None:
    keys(
        sampling,
        {
            "temperature",
            "top_p",
            "top_k",
            "min_p",
            "presence_penalty",
            "repetition_penalty",
        },
    )
    for name, low, high in [
        ("temperature", 0, 2),
        ("top_p", 0.000001, 1),
        ("min_p", 0, 1),
        ("presence_penalty", -2, 2),
        ("repetition_penalty", 0.000001, 3),
    ]:
        number(sampling[name], low, high)
    number(sampling["top_k"], 1, 1000, integer=True)


def generation_body(profile: dict[str, Any], row: dict[str, Any]) -> dict[str, Any]:
    """Keep stage prompts unchanged; all effective generation options are explicit."""
    keys(row, {"id", "messages"}, {"generation", "case_id", "stage"})
    if not isinstance(row["id"], str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", row["id"]
    ):
        raise EngineError("invalid_request_id")
    messages = row["messages"]
    if not isinstance(messages, list) or not messages:
        raise EngineError("messages_required")
    for message in messages:
        keys(message, {"role", "content"})
        if message["role"] not in {"system", "user", "assistant"} or not isinstance(
            message["content"], str
        ):
            raise EngineError("text_only_messages_required")
    overrides = row.get("generation", {})
    allowed = set(profile["generation"]) | set(profile["sampling"]["thinking"])
    keys(overrides, set(), allowed)
    options = {**profile["generation"], **overrides}
    if type(options["thinking"]) is not bool:
        raise EngineError("explicit_thinking_boolean_required")
    sampling = copy.deepcopy(
        profile["sampling"]["thinking" if options["thinking"] else "non_thinking"]
    )
    sampling.update({key: value for key, value in overrides.items() if key in sampling})
    validate_sampling(sampling)
    number(
        options["max_tokens"], 1, profile["server"]["max_model_len"] - 1, integer=True
    )
    number(options["seed"], 0, 2**31 - 1, integer=True)
    return {
        "model": profile["model"]["served_name"],
        "messages": messages,
        **sampling,
        "max_tokens": options["max_tokens"],
        "seed": options["seed"],
        "chat_template_kwargs": {"enable_thinking": options["thinking"]},
        "stream": True,
        "stream_options": {"include_usage": True},
    }
