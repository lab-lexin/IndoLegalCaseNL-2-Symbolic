"""Inspect JSON keys and bounded cycles of SR records during generation."""

from __future__ import annotations

import hashlib
import json
import re
from collections import OrderedDict, deque

_EVENT_COUNTER = re.compile(r"(ev_.+)_([0-9]{1,12})")
_MAX_TRACKED_KEYS = 4096


class StructuredGuard:
    """Track JSON object keys and compare records across arbitrary SSE chunks.

    Only the record's own ID is ignored for exact comparisons. Reference-pattern
    comparisons replace previously seen statement references with relative offsets;
    entity IDs, predicates, literals, quantities and negation remain unchanged.
    A separate heuristic compares numbered event IDs in consecutive record cycles.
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
        limit = max(
            policy["min_spo_repetitions"], policy["min_reference_repetitions"],
            policy["min_counted_id_repetitions"],
        )
        self.exact = deque(maxlen=limit * policy["max_spo_cycle_length"])
        self.relative = deque(maxlen=self.exact.maxlen)
        self.counted = deque(maxlen=self.exact.maxlen)
        self.tracked_keys = 0
        self.ids = OrderedDict()
        self.position = 0

    def _reset(self):
        self.exact.clear()
        self.relative.clear()
        self.counted.clear()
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
            ).encode("utf-8", errors="surrogatepass")
        ).hexdigest()

    def _cycle(self, values, repetitions):
        for width in range(1, self.policy["max_spo_cycle_length"] + 1):
            span = width * repetitions
            if len(values) >= span:
                tail = list(values)[-span:]
                if None not in tail and tail == tail[-width:] * repetitions:
                    return width, span
        return None

    def _counted_cycle(self, history, fields, id_positions, scope):
        """Require the same consecutive records with monotonically advancing IDs."""
        shape, counters = list(fields), []
        for index in id_positions:
            field = fields[index]
            match = _EVENT_COUNTER.fullmatch(field) if isinstance(field, str) else None
            if match:
                shape[index] = ["event_id_stem", match[1]]
                counters.append(int(match[2]))
        history.append((self._signature(shape), tuple(counters)))
        if not counters:
            return None
        repetitions = self.policy["min_counted_id_repetitions"]
        for width in range(1, self.policy["max_spo_cycle_length"] + 1):
            span = width * repetitions
            if len(history) < span:
                break
            tail = list(history)[-span:]
            signatures = [signature for signature, _ in tail]
            if signatures != signatures[:width] * repetitions:
                continue
            increments = [
                tuple(a - b for b, a in zip(before, after))
                for (_, before), (_, after) in zip(tail, tail[width:])
            ]
            first = increments[:width]
            flat = [step for position in first for step in position]
            if any(step > 0 for step in flat) and all(step >= 0 for step in flat):
                if increments == first * (repetitions - 1):
                    return {
                        "code": "degenerate_counted_id_cycle",
                        "cycle_length": width,
                        "repetitions": repetitions,
                        "records_in_cycle": span,
                        "scope": scope,
                        "signature_sha256": signatures[-1],
                    }
        return None

    def _statement(self, raw):
        try:
            value = json.loads(raw)
        except (ValueError, RecursionError):
            self.exact.clear()
            self.relative.clear()
            self.counted.clear()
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
            self.counted.clear()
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
            self.counted.clear()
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
        return self._counted_cycle(self.counted, spo, (0, 2), "same_statements_array")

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
                if self.stack and self.stack[-1]["awaiting_value"]:
                    frame = self.stack[-1]
                    frame["awaiting_value"] = False
                    if frame["entries"] is not None:
                        if self.last_string is None:
                            frame["entries"].clear()
                        else:
                            return self._counted_cycle(
                                frame["entries"], (frame["key"], self.last_string),
                                (0,), "same_objects_dictionary",
                            )
            return None
        if char == '"':
            self.in_string = True
            self.token = ['"']
        elif char == ":" and self.stack and self.stack[-1]["kind"] == "{":
            frame = self.stack[-1]
            frame["key"] = key = self.last_string
            frame["awaiting_value"] = True
            self.last_string = None
            if key is not None:
                if key in frame["keys"]:
                    return {
                        "code": "stream_duplicate_json_key",
                        "key": key[:160],
                        "scope": "same_json_object",
                    }
                if self.tracked_keys < _MAX_TRACKED_KEYS:
                    frame["keys"].add(key)
                    self.tracked_keys += 1
        elif char in "{[":
            if len(self.stack) >= 256:
                self.disabled = True
                self.capture = None
                self.stack.clear()
                self._reset()
                return None
            parent = self.stack[-1] if self.stack else None
            relation = parent["key"] if parent and parent["kind"] == "{" else None
            self.last_string = None
            if parent and parent["awaiting_value"]:
                parent["awaiting_value"] = False
                if parent["entries"] is not None:
                    parent["entries"].clear()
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
                    self.counted.clear()
            self.stack.append({
                "kind": char, "key": None, "relation": relation,
                "keys": set(), "awaiting_value": False,
                "entries": (
                    deque(maxlen=self.exact.maxlen)
                    if char == "{" and relation == "objects" else None
                ),
            })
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
                    self.counted.clear()
                self.capture = None
            self.tracked_keys -= len(self.stack.pop()["keys"])
            self.last_string = None
            return result
        elif not char.isspace():
            self.last_string = None
            if self.stack and self.stack[-1]["awaiting_value"]:
                frame = self.stack[-1]
                frame["awaiting_value"] = False
                if frame["entries"] is not None:
                    frame["entries"].clear()
        return None
