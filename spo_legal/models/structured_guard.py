"""Bounded streaming inspection of complete SR statements; never repairs output."""

from __future__ import annotations

import hashlib
import json
from collections import OrderedDict, deque


class StructuredGuard:
    """Compare statements within one statements array, across arbitrary SSE chunks.

    Only the record's own ID is ignored for exact comparisons. Reference-pattern
    comparisons replace previously seen statement references with relative offsets;
    entity IDs, predicates, literals, quantities and negation remain unchanged.
    """

    def __init__(self, policy: dict):
        self.policy = policy
        self.stack = []
        self.in_string = self.escape = False
        self.token = []
        self.last_string = None
        self.capture = None
        self.capture_depth = None
        self.capture_overflow = False
        self.disabled = False
        limit = max(policy["min_spo_repetitions"], policy["min_reference_repetitions"])
        self.exact = deque(maxlen=limit * policy["max_spo_cycle_length"])
        self.relative = deque(maxlen=self.exact.maxlen)
        self.ids = OrderedDict()
        self.position = 0

    def _reset(self):
        self.exact.clear()
        self.relative.clear()
        self.ids.clear()
        self.position = 0

    @staticmethod
    def _signature(value):
        return hashlib.sha256(
            json.dumps(
                value,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ).encode()
        ).hexdigest()

    def _cycle(self, values, repetitions):
        for width in range(1, self.policy["max_spo_cycle_length"] + 1):
            span = width * repetitions
            if len(values) >= span:
                tail = list(values)[-span:]
                if None not in tail and tail == tail[-width:] * repetitions:
                    return width, span
        return None

    def _statement(self, raw):
        try:
            value = json.loads(raw)
        except (ValueError, RecursionError):
            self.exact.clear()
            self.relative.clear()
            return None
        if (
            not isinstance(value, dict)
            or set(value) != {"id", "spo"}
            or not isinstance(value["id"], str)
            or not isinstance(value["spo"], list)
            or len(value["spo"]) != 3
            or any(type(v) not in (str, int, float, type(None)) for v in value["spo"])
        ):
            self.exact.clear()
            self.relative.clear()
            return None
        spo = value["spo"]
        self.position += 1
        relative, has_reference = [], False
        for index, argument in enumerate(spo):
            if index != 1 and isinstance(argument, str) and argument in self.ids:
                relative.append(
                    ["statement_offset", self.ids[argument] - self.position]
                )
                has_reference = True
            else:
                relative.append(["literal", argument])
        try:
            self.exact.append(self._signature(spo))
            self.relative.append(self._signature(relative) if has_reference else None)
        except ValueError:  # Non-finite numbers belong to downstream validation.
            self.exact.clear()
            self.relative.clear()
            return None
        if len(value["id"]) <= 256:
            self.ids[value["id"]] = self.position
            self.ids.move_to_end(value["id"])
        if len(self.ids) > 4096:
            self.ids.popitem(last=False)
        for code, values, count in (
            (
                "degenerate_spo_repetition",
                self.exact,
                self.policy["min_spo_repetitions"],
            ),
            (
                "degenerate_reference_pattern",
                self.relative,
                self.policy["min_reference_repetitions"],
            ),
        ):
            match = self._cycle(values, count)
            if match:
                width, records = match
                return {
                    "code": code,
                    "cycle_length": width,
                    "repetitions": count,
                    "records_in_cycle": records,
                    "statement_position": self.position,
                    "last_statement_id": value["id"][:160],
                    "last_spo": [v[:256] if isinstance(v, str) else v for v in spo],
                    "signature_sha256": values[-1],
                    "scope": "same_statements_array",
                }
        return None

    def feed(self, char):
        if self.disabled:
            return None
        if self.capture is not None:
            if len(self.capture) < self.policy["max_statement_characters"]:
                self.capture.append(char)
            else:
                self.capture_overflow = True
        if self.in_string:
            if len(self.token) < 4096:
                self.token.append(char)
            if self.escape:
                self.escape = False
            elif char == "\\":
                self.escape = True
            elif char == '"':
                self.in_string = False
                try:
                    self.last_string = json.loads("".join(self.token))
                except ValueError:
                    self.last_string = None
            return None
        if char == '"':
            self.in_string = True
            self.token = ['"']
        elif char == ":" and self.stack and self.stack[-1]["kind"] == "{":
            self.stack[-1]["key"] = self.last_string
        elif char in "{[":
            if len(self.stack) >= 256:
                self.disabled = True
                self.capture = None
                self.stack.clear()
                self._reset()
                return None
            parent = self.stack[-1] if self.stack else None
            relation = parent["key"] if parent and parent["kind"] == "{" else None
            if char == "[" and relation == "statements":
                self._reset()
            if parent and parent["kind"] == "[" and parent["relation"] == "statements":
                if char == "{":
                    self.capture = ["{"]
                    self.capture_depth = len(self.stack) + 1
                    self.capture_overflow = False
                else:
                    self.exact.clear()
                    self.relative.clear()
            self.stack.append({"kind": char, "key": None, "relation": relation})
        elif char in "}]":
            if not self.stack:
                return None
            result = None
            if self.capture is not None and len(self.stack) == self.capture_depth:
                if not self.capture_overflow and char == "}":
                    result = self._statement("".join(self.capture))
                else:
                    self.exact.clear()
                    self.relative.clear()
                self.capture = None
            self.stack.pop()
            return result
        return None
