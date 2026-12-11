"""Decode chat SSE payloads; request retries and durable recording stay in the client."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Iterator


@dataclass(frozen=True)
class StreamDelta:
    content: str
    reasoning: str
    finish_reason: str | None


def decode_event(line: bytes) -> tuple[bool, dict | None]:
    """Return the completion marker or one JSON payload; ignore SSE control lines."""
    if not line.startswith(b"data:"):
        return False, None
    data = line[5:].strip()
    if data == b"[DONE]":
        return True, None
    chunk = json.loads(data)
    if not isinstance(chunk, dict):
        raise ValueError("endpoint_stream_error")
    return False, chunk


def choice_deltas(chunk: dict) -> Iterator[StreamDelta]:
    """One configured completion, with content and optional reasoning kept separate."""
    choices = chunk.get("choices", [])
    if not isinstance(choices, list):
        raise ValueError("invalid_stream_choices")
    for choice in choices:
        if not isinstance(choice, dict) or choice.get("index", 0) != 0:
            raise ValueError("unexpected_multiple_completions")
        delta = choice.get("delta") or {}
        if not isinstance(delta, dict):
            raise ValueError("invalid_stream_delta")
        content = delta.get("content") or ""
        thought = delta.get("reasoning") or delta.get("reasoning_content") or ""
        if not isinstance(content, str) or not isinstance(thought, str):
            raise ValueError("unexpected_stream_content_type")
        yield StreamDelta(content, thought, choice.get("finish_reason"))
