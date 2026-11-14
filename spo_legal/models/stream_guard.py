"""Bound whitespace, exact text cycles and structured SR repetition in streams."""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.models.structured_guard import StructuredGuard

DEFAULT_POLICY = {
    "enabled": True,
    "max_consecutive_whitespace": 256,
    "min_repetitions": 32,
    "min_repeated_characters": 256,
    "max_pattern_characters": 128,
    "structured_enabled": True,
    "min_spo_repetitions": 12,
    "min_reference_repetitions": 32,
    "max_spo_cycle_length": 8,
    "max_statement_characters": 65536,
}


def stream_guard_policy(value: object = None) -> dict:
    if value is None:
        value = {}
    if not isinstance(value, dict) or value.keys() - DEFAULT_POLICY.keys():
        raise InputError("invalid_stream_guard_policy")
    policy = {**DEFAULT_POLICY, **value}
    if type(policy["enabled"]) is not bool:
        raise InputError("invalid_stream_guard_policy")
    if type(policy["structured_enabled"]) is not bool:
        raise InputError("invalid_stream_guard_policy")
    bounds = {
        "max_consecutive_whitespace": (64, 65536),
        "min_repetitions": (8, 128),
        "min_repeated_characters": (128, 8192),
        "max_pattern_characters": (1, 256),
        "min_spo_repetitions": (8, 256),
        "min_reference_repetitions": (16, 256),
        "max_spo_cycle_length": (1, 16),
        "max_statement_characters": (1024, 1048576),
    }
    for key, (low, high) in bounds.items():
        if type(policy[key]) is not int or not low <= policy[key] <= high:
            raise InputError("invalid_stream_guard_policy")
    return policy


class StreamGuardError(ValueError):
    """An operational generation abort, never a retryable transport failure."""

    def __init__(self, code: str, details: dict):
        super().__init__(code)
        self.code, self.details = code, details


class StreamGuard:
    """One bounded detector per attempt/channel; no shared state or text rewriting.

    JSON whitespace is counted outside strings only. Repetition compares exact
    non-whitespace character patterns, so indentation cannot mask a loop. This is
    a configurable heuristic, not a semantic or structural validity certificate.
    JSON content also checks complete statement content and reference-offset cycles.
    """

    def __init__(self, policy: dict, channel: str, *, json_mode: bool = False):
        self.policy, self.channel, self.json_mode = policy, channel, json_mode
        self.in_string = self.escaped = False
        self.whitespace = self.since_check = 0
        self.tail = ""
        self.structured = (
            StructuredGuard(policy)
            if json_mode and channel == "content" and policy["structured_enabled"]
            else None
        )
        self.window = max(
            policy["max_pattern_characters"] * policy["min_repetitions"],
            policy["min_repeated_characters"] + policy["max_pattern_characters"],
        )

    def feed(self, text: str) -> None:
        if not self.policy["enabled"]:
            return
        for char in text:
            if self.structured is not None:
                failure = self.structured.feed(char)
                if failure:
                    code = failure.pop("code")
                    raise StreamGuardError(code, {"channel": self.channel, **failure})
            eligible = not self.json_mode or not self.in_string
            if char.isspace() and eligible:
                self.whitespace += 1
                if self.whitespace >= self.policy["max_consecutive_whitespace"]:
                    raise StreamGuardError("degenerate_whitespace", {
                        "channel": self.channel,
                        "consecutive_whitespace": self.whitespace,
                        "limit": self.policy["max_consecutive_whitespace"],
                    })
            else:
                self.whitespace = 0
            if self.json_mode:
                if self.in_string:
                    if self.escaped:
                        self.escaped = False
                    elif char == "\\":
                        self.escaped = True
                    elif char == '"':
                        self.in_string = False
                elif char == '"':
                    self.in_string = True
            if not char.isspace():
                self.tail += char
                self.since_check += 1
                if self.since_check >= 64:
                    self.tail = self.tail[-self.window:]
                    self.since_check = 0
                    self._check_repetition()

    def _check_repetition(self) -> None:
        for width in range(1, self.policy["max_pattern_characters"] + 1):
            count = max(
                self.policy["min_repetitions"],
                (self.policy["min_repeated_characters"] + width - 1) // width,
            )
            span = width * count
            if span <= len(self.tail) and self.tail[-span:] == self.tail[-width:] * count:
                raise StreamGuardError("degenerate_repetition", {
                    "channel": self.channel,
                    "pattern_characters": width,
                    "repetitions": count,
                    "repeated_characters": span,
                    "whitespace_ignored": True,
                })
