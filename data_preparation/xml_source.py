"""Read preserved XML and locate its original text coordinates."""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass
from xml.parsers import expat


@dataclass
class Source:
    """Masked XML markup retains exact offsets into the original UTF-8 text."""

    text: str
    body: str
    metadata: dict[str, str]
    sections: list[tuple[int, int, str]]
    lines: list[tuple[int, int, str]]
    line_starts: list[int]

    def anchor(self, start: int, end: int) -> dict[str, int]:
        if not 0 <= start <= end <= len(self.text):
            raise ValueError("source span is outside the XML text")
        while start < end and self.body[start].isspace():
            start += 1
        while end > start and self.body[end - 1].isspace():
            end -= 1
        first = bisect.bisect_right(self.line_starts, start) - 1
        last = bisect.bisect_right(self.line_starts, end) - 1
        return {
            "start_offset": start,
            "end_offset": end,
            "start_line": first + 1,
            "start_column": start - self.line_starts[first],
            "end_line": last + 1,
            "end_column": end - self.line_starts[last],
        }

    def tags(self, start: int, end: int) -> list[str]:
        return list(
            dict.fromkeys(tag for a, b, tag in self.sections if a < end and b > start)
        )


def read_source(raw: bytes) -> Source:
    """Read XML internally; no converted copy of the full document is exported."""
    text = raw.decode("utf-8-sig")
    parser = expat.ParserCreate()
    depth = 0
    current: tuple[int, str] | None = None
    metadata: dict[str, str] = {}
    sections = []

    def character_offset(byte_offset: int) -> int:
        return len(raw[:byte_offset].decode("utf-8-sig"))

    def start_element(name: str, attrs: dict[str, str]) -> None:
        nonlocal depth, current, metadata
        if depth == 0:
            metadata = dict(attrs)
        elif depth == 1:
            tag_end = raw.find(b">", parser.CurrentByteIndex)
            current = (character_offset(tag_end + 1), name)
        depth += 1

    def end_element(name: str) -> None:
        nonlocal depth, current
        depth -= 1
        if depth == 1 and current is not None:
            begin, tag = current
            finish = max(begin, character_offset(parser.CurrentByteIndex))
            sections.append((begin, finish, tag))
            current = None

    parser.StartElementHandler = start_element
    parser.EndElementHandler = end_element
    parser.Parse(raw, True)
    masked = [char if char in "\r\n" else " " for char in text]
    for begin, finish, _ in sections:
        masked[begin:finish] = text[begin:finish]
    body = "".join(masked)
    # Inline markup is hidden for matching only; source text and offsets stay intact.
    body = re.sub(
        r"<[^>]*>",
        lambda match: "".join(c if c in "\r\n" else " " for c in match.group()),
        body,
    )
    lines = [
        (match.start(), match.end(), match.group())
        for match in re.finditer(r"[^\r\n]+", body)
        if match.group().strip()
    ]
    starts = [0] + [match.end() for match in re.finditer(r"\n", text)]
    return Source(text, body, metadata, sections, lines, starts)
