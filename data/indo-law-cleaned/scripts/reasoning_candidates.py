"""Locate source-linked article analyses and their actual element discussions."""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass
from typing import Any
from xml.parsers import expat

ARTICLE = re.compile(
    r"\bpasal\s+(?P<number>\d+[a-z]?)(?!\w)"
    r"(?P<qualifiers>(?:\s+(?:(?:dan|atau)\s+)?(?:ayat|ke|huruf)\s*\(?\s*"
    r"(?:\d+|[a-z])(?!\w)(?:\s*\))?(?:\s+[a-z](?!\w))?)*)",
    re.I,
)
STATUTE = re.compile(
    r"\b(?P<code>kuhap|kuhp)\b|"
    r"\bkitab\s+undang[\s-]+undang\s+hukum\s+(?P<full_code>acara\s+pidana|pidana)\b|"
    r"\b(?:undang[\s-]+undang|uu)(?:\s+(?:republik\s+indonesia|ri))?"
    r"\s+(?:nomor\s+|nomer\s+|no\.?\s*)?(?P<number>\d+)\s+"
    r"(?:tahun\s+)?(?P<year>\d{4})\b",
    re.I,
)
BRANCH = re.compile(
    r"\bdakwaan\b.{0,40}?\b"
    r"(tunggal|primair|primer|subsidair|subsider|kesatu|kedua|ketiga|"
    r"ke\s+satu|ke\s+dua|ke\s+tiga)\b",
    re.I,
)
NUMBER_WORDS = {
    "pertama": 1,
    "satu": 1,
    "dua": 2,
    "tiga": 3,
    "empat": 4,
    "lima": 5,
    "enam": 6,
    "tujuh": 7,
    "delapan": 8,
    "sembilan": 9,
    "sepuluh": 10,
}
REVIEW_STATUS = "candidate_needs_review"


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


def branch_label(text: str) -> str | None:
    matches = list(BRANCH.finditer(text))
    return matches[-1][1].lower() if matches else None


@dataclass
class Paragraph:
    """A matching window delimited by court discourse cues, not physical lines."""

    start: int
    end: int
    text: str


@dataclass
class Heading:
    start: int
    prefix_end: int
    number: int | None
    style: str


def compile_patterns(config: dict[str, Any]) -> dict[str, re.Pattern[str]]:
    if config.get("protocol_version") != "reasoning-candidates-v2":
        raise ValueError("unsupported reasoning configuration protocol")
    if (
        type(config.get("statute_lookahead_chars")) is not int
        or config["statute_lookahead_chars"] < 1
    ):
        raise ValueError("statute_lookahead_chars must be positive")
    required = {
        "paragraph_start",
        "introduction_frame",
        "introduction",
        "judicial_cue",
        "selection",
        "continuation",
        "element_heading",
        "heading_reference",
        "conclusion",
        "stop",
        "post_analysis",
        "defence",
        "reuse",
    }
    missing = sorted(
        name for name in required if not isinstance(config.get(name + "_pattern"), str)
    )
    if missing:
        raise ValueError(f"missing reasoning patterns: {', '.join(missing)}")
    return {
        key.removesuffix("_pattern"): re.compile(value, re.I | re.M | re.S)
        for key, value in config.items()
        if key.endswith("_pattern")
    }


def paragraphs(source: Source, patterns: dict[str, re.Pattern[str]]) -> list[Paragraph]:
    starts = sorted(
        {
            0,
            *(
                match.start()
                for match in patterns["paragraph_start"].finditer(source.body)
            ),
        }
    )
    return [
        Paragraph(a, b, source.body[a:b])
        for a, b in zip(starts, starts[1:] + [len(source.body)])
        if source.body[a:b].strip()
    ]


def find_articles(
    source: Source, units: list[Paragraph], config: dict[str, Any]
) -> list[dict[str, Any]]:
    """Allow a citation's statute to cross a newline within its discourse window."""
    matches = list(ARTICLE.finditer(source.body))
    starts = [unit.start for unit in units]
    mentions = []
    for index, match in enumerate(matches):
        unit = units[max(0, bisect.bisect_right(starts, match.start()) - 1)]
        stop = min(unit.end, match.end() + config["statute_lookahead_chars"])
        if index + 1 < len(matches):
            stop = min(stop, matches[index + 1].start())
        law = STATUTE.search(source.body, match.end(), stop)
        end = law.end() if law else match.end()
        statute = None
        if law:
            if law["code"]:
                statute = law["code"].upper()
            elif law["full_code"]:
                statute = (
                    "KUHAP" if law["full_code"].lower().startswith("acara") else "KUHP"
                )
            else:
                statute = f"UU {law['number']}/{law['year']}"
        qualifiers_need_review = bool(
            law
            and re.search(
                r"\b(?:ayat|ke|huruf)\b", source.body[match.end() : law.start()], re.I
            )
        )
        qualifiers = (
            source.text[match.end("number") : law.start()].strip()
            if qualifiers_need_review
            else match["qualifiers"].strip()
        )
        mentions.append(
            {
                "mention_id": f"m{index + 1}",
                "article_number": match["number"].lower(),
                "qualifiers_text": qualifiers,
                "statute": statute,
                "statute_resolution": "explicit_suffix" if law else "unresolved",
                "qualifiers_need_review": qualifiers_need_review,
                "citation_text": source.text[match.start() : end].strip(),
                "context_quote": source.text[
                    max(unit.start, match.start() - 140) : min(unit.end, end + 140)
                ].strip(),
                **source.anchor(match.start(), end),
            }
        )
    for index in range(len(mentions) - 2, -1, -1):
        item, following = mentions[index : index + 2]
        between = source.body[matches[index].end() : matches[index + 1].start()].strip()
        if (
            not item["statute"]
            and following["statute"]
            and re.fullmatch(r"jo\.?|juncto|j\s*\.\s*o\s*\.", between, re.I)
        ):
            item["statute"] = following["statute"]
            item["statute_resolution"] = "shared_trailing_citation"
    return mentions


def basis_identity(basis: list[dict[str, Any]]) -> tuple:
    return tuple(
        sorted(
            {
                (
                    item["statute"] or "",
                    item["article_number"],
                    " ".join(item["qualifiers_text"].split()),
                )
                for item in basis
            }
        )
    )


def restates_basis(
    current: list[dict[str, Any]], previous: list[dict[str, Any]]
) -> bool:
    """A marked recap may omit a statute or trailing qualifiers already stated."""
    if not current or {item["article_number"] for item in current} != {
        item["article_number"] for item in previous
    }:
        return False
    for item in current:
        tokens = re.findall(r"[a-z]+|\d+", item["qualifiers_text"].lower())
        compatible = False
        for prior in previous:
            prior_tokens = re.findall(r"[a-z]+|\d+", prior["qualifiers_text"].lower())
            if (
                item["article_number"] == prior["article_number"]
                and (not item["statute"] or item["statute"] == prior["statute"])
                and tokens == prior_tokens[: len(tokens)]
            ):
                compatible = True
                break
        if not compatible:
            return False
    return True


def find_introductions(
    source: Source,
    units: list[Paragraph],
    mentions: list[dict[str, Any]],
    patterns: dict[str, re.Pattern[str]],
) -> list[dict[str, Any]]:
    """Carry explicit analysis context through continuations; retain unresolved bases."""
    introductions = []
    for position, unit in enumerate(units):
        if not patterns["introduction_frame"].search(unit.text):
            continue
        match = patterns["introduction"].search(unit.text)
        if not match:
            continue
        header_end = unit.start + match.end()
        prefix = unit.text[: match.end()]
        if patterns["conclusion"].search(prefix):
            continue
        selection = list(patterns["selection"].finditer(prefix))
        choice_start = unit.start + selection[-1].start() if selection else unit.start
        basis = [
            item
            for item in mentions
            if choice_start <= item["start_offset"] < header_end
        ]
        flags = []
        judicial_context = patterns["judicial_cue"].search(prefix)
        if not judicial_context and basis:
            for neighbour in (
                units[max(0, position - 1) : position]
                + units[position + 1 : position + 2]
            ):
                if patterns["judicial_cue"].search(neighbour.text[:500]):
                    judicial_context = True
                    flags.append("judicial_cue_from_adjacent_context")
                    break
        if not judicial_context:
            continue
        previous = introductions[-1] if introductions else None
        continuation = patterns["continuation"].search(prefix)
        if (
            not basis
            and not continuation
            and not re.search(r"\bdakwaan\b|\bdidakwa\b|\bdidakwakan\b", prefix, re.I)
        ):
            continue
        if (
            continuation
            and previous
            and (not basis or restates_basis(basis, previous["basis"]))
        ):
            between = source.body[previous["header_end"] : unit.start]
            if not patterns["conclusion"].search(between):
                previous["header_ranges"].append((unit.start, header_end))
                previous["flags"].append("continuation_kept_with_existing_analysis")
                continue
        if not basis and not continuation and position:
            preceding = units[position - 1]
            if re.search(r"dakwaan|didakwa|didakwakan", preceding.text, re.I):
                candidates = [
                    item
                    for item in mentions
                    if preceding.start <= item["start_offset"] < preceding.end
                ]
                if len(basis_identity(candidates)) == 1:
                    basis = candidates
                    flags.append("basis_from_preceding_charge_context")
        if not basis:
            flags.append("analysis_basis_unresolved")
        elif any(not item["statute"] for item in basis):
            flags.append("analysis_statute_unresolved")
        if any(item.get("qualifiers_need_review") for item in basis):
            flags.append("article_qualifiers_need_review")
        branch = branch_label(source.body[choice_start:header_end])
        if (
            previous
            and basis
            and basis_identity(basis) == basis_identity(previous["basis"])
        ):
            between = source.body[previous["header_end"] : unit.start]
            compatible = (
                not branch or not previous["branch"] or branch == previous["branch"]
            )
            if compatible and not patterns["conclusion"].search(between):
                previous["header_ranges"].append((unit.start, header_end))
                previous["flags"].append("repeated_introduction_merged")
                continue
        introductions.append(
            {
                "start": unit.start,
                "header_end": header_end,
                "branch": branch,
                "basis": basis,
                "flags": flags,
                "header_ranges": [(unit.start, header_end)],
            }
        )
    return introductions


def ordinal(value: str | None) -> int | None:
    if value is None:
        return None
    word = value.lower().replace(" ", "")
    if word.isdigit():
        return int(word)
    if word.startswith("ke"):
        word = word[2:]
    if word in NUMBER_WORDS:
        return NUMBER_WORDS[word]
    if re.fullmatch(r"[ivx]+", word):
        values = {"i": 1, "v": 5, "x": 10}
        return sum(
            -values[c]
            if i + 1 < len(word) and values[c] < values[word[i + 1]]
            else values[c]
            for i, c in enumerate(word)
        )
    return None


def find_headings(
    source: Source,
    start: int,
    end: int,
    patterns: dict[str, re.Pattern[str]],
) -> list[Heading]:
    """Recognise inline divisions while rejecting element references in conclusions."""
    headings = []
    for match in patterns["element_heading"].finditer(source.body, start, end):
        before = source.body[max(start, match.start() - 110) : match.start()]
        after = source.body[match.end() : min(end, match.end() + 100)].lstrip()
        if patterns["heading_reference"].search(after):
            continue
        if match["ad"] and re.search(r"\bunsur\s+(?:ke\s*)?$", before, re.I):
            continue
        number = ordinal(match["ad_number"] or match["unsur_number"])
        style = (
            "ad" if match["ad"] else "tentang_unsur" if match["tentang"] else "unsur"
        )
        heading_start = match.start()
        if style != "ad":
            line_start = source.body.rfind("\n", start, match.start()) + 1
            line_prefix = source.body[max(start, line_start) : match.start()].strip()
            discourse = re.search(
                r"\bmenimbang\s+bahwa\s+(?:(?:akan\s+)?(?:dibuktikan|dipertimbangkan)\s+)?$",
                before,
                re.I,
            )
            inline_intro = re.search(
                r"(?:berikut|satu\s+per\s+satu|terpenuhi|terbukti)\s*$", before, re.I
            )
            if line_prefix and not discourse and not inline_intro:
                continue
            if discourse:
                heading_start = max(
                    start, match.start() - len(before) + discourse.start()
                )
            if (
                headings
                and number is not None
                and number == headings[-1].number
                and style == "unsur"
            ):
                continue
        headings.append(Heading(heading_start, match.end(), number, style))
    return headings


def boundaries(
    source: Source,
    intro: dict[str, Any],
    limit: int,
    units: list[Paragraph],
    patterns: dict[str, re.Pattern[str]],
    next_intro: bool,
) -> tuple[int, int, str, str, list[str]]:
    """Close at discourse cues; keep later defence reasoning at block level."""
    relevant = [
        Paragraph(
            max(unit.start, intro["header_end"]),
            min(unit.end, limit),
            source.body[max(unit.start, intro["header_end"]) : min(unit.end, limit)],
        )
        for unit in units
        if unit.end > intro["header_end"] and unit.start < limit
    ]
    closing = None
    for position, unit in enumerate(relevant):
        text = unit.text[: max(0, limit - unit.start)].strip()
        if patterns["post_analysis"].search(text):
            return (
                unit.start,
                closing.start if closing else unit.start,
                "post_analysis_cue",
                text,
                ["post_conclusion_reasoning_present"]
                if closing
                else ["end_boundary_needs_review"],
            )
        stopped = patterns["stop"].search(text)
        concluded = patterns["conclusion"].search(text)
        if not stopped and not concluded:
            continue
        if stopped:
            return (
                min(unit.end, limit),
                min(unit.end, limit),
                "explicit_stop_statement",
                text,
                ["later_elements_not_examined_as_stated"],
            )
        if closing is None:
            closing = unit
            if unit.start == intro["header_end"]:
                # If the whole discussion shares the introduction's discourse
                # window, retain its headings before the inline closing phrase.
                closing = Paragraph(unit.start + concluded.start(), unit.end, unit.text)
        following = relevant[position + 1 :]
        tail = []
        for later in following:
            if patterns["post_analysis"].search(later.text.strip()):
                break
            tail.append(later)
        if any(
            patterns["defence"].search(later.text)
            and re.search(r"\bunsur\b", later.text, re.I)
            for later in tail
        ):
            # Preserve the continuation on the parent block, without attributing
            # a defence about several elements to the final numbered element.
            continue
        return (
            min(unit.end, limit),
            closing.start,
            "overall_element_conclusion",
            text,
            [],
        )
    flags = ["end_boundary_needs_review"]
    if closing:
        flags.append("post_conclusion_reasoning_present")
    return (
        limit,
        closing.start if closing else limit,
        "next_analysis_introduction" if next_intro else "document_end",
        "",
        flags,
    )


def build_index(source: Source, config: dict[str, Any]) -> tuple[list, list, list]:
    patterns = compile_patterns(config)
    units = paragraphs(source, patterns)
    mentions = find_articles(source, units, config)
    intros = find_introductions(source, units, mentions, patterns)
    blocks, elements = [], []
    signatures: dict[tuple, list[dict[str, Any]]] = {}
    for position, intro in enumerate(intros):
        start = intro["start"]
        next_intro = position + 1 < len(intros)
        limit = intros[position + 1]["start"] if next_intro else len(source.text)
        end, element_end, method, evidence, end_flags = boundaries(
            source, intro, limit, units, patterns, next_intro
        )
        headings = find_headings(source, intro["header_end"], element_end, patterns)
        flags = list(intro["flags"]) + end_flags
        block_id = f"a{position + 1}"
        tags = source.tags(start, end)
        if tags != ["pertimbangan_hukum"]:
            flags.append("source_tag_differs_from_pertimbangan_hukum")
        if len(tags) > 1:
            flags.append("crosses_original_xml_sections")
        if not headings:
            flags.append("no_element_headings_detected")
        numbers = [heading.number for heading in headings]
        if any(number is None for number in numbers):
            flags.append("unnumbered_element_heading")
        numeric = [number for number in numbers if number is not None]
        if numeric and numeric != list(range(1, len(numeric) + 1)):
            flags.append("nonconsecutive_element_numbers")
        if headings and "later_elements_not_examined_as_stated" not in flags:
            list_text = source.body[intro["header_end"] : headings[0].start]
            listed = [
                int(value)
                for value in re.findall(r"^[ \t]*(\d{1,2})\s+", list_text, re.M)
            ]
            if (
                len(listed) > 1
                and listed == list(range(1, len(listed) + 1))
                and len(headings) != len(listed)
            ):
                flags.append("intro_list_and_discussion_counts_differ")
        for index, heading in enumerate(headings):
            finish = (
                headings[index + 1].start if index + 1 < len(headings) else element_end
            )
            quote_end = finish
            newline = source.body.find("\n", heading.prefix_end, finish)
            if newline >= 0:
                quote_end = newline
            body = re.search(
                r"\bmenimbang\b", source.body[heading.prefix_end : quote_end], re.I
            )
            if body:
                quote_end = heading.prefix_end + body.start()
            element_flags = (
                [] if heading.number is not None else ["unnumbered_element_heading"]
            )
            if patterns["reuse"].search(source.body[heading.start : finish]):
                element_flags.append("possible_reuse_of_earlier_reasoning")
            elements.append(
                {
                    "analysis_id": block_id,
                    "element_id": f"{block_id}_e{index + 1}",
                    "source_element_number": heading.number,
                    "heading_quote": source.text[heading.start : quote_end].strip(),
                    "original_xml_tags": source.tags(heading.start, finish),
                    "flags": element_flags,
                    "review_status": REVIEW_STATUS,
                    **source.anchor(heading.start, finish),
                }
            )
        block = {
            "analysis_id": block_id,
            "charge_branch_candidate": intro["branch"],
            "basis_articles": [
                {
                    key: item[key]
                    for key in (
                        "article_number",
                        "qualifiers_text",
                        "statute",
                        "statute_resolution",
                        "citation_text",
                    )
                }
                for item in intro["basis"]
            ],
            "basis_mention_ids": [item["mention_id"] for item in intro["basis"]],
            "introduction_quotes": [
                source.text[a:b].strip() for a, b in intro["header_ranges"]
            ],
            "original_xml_tags": tags,
            "element_heading_count": len(headings),
            "source_element_numbers": numbers,
            "end_method": method,
            "end_evidence_quote": evidence,
            "flags": list(dict.fromkeys(flags)),
            "review_status": REVIEW_STATUS,
            **source.anchor(start, end),
        }
        blocks.append(block)
        signature = (basis_identity(intro["basis"]), intro["branch"], tuple(numbers))
        if headings and (intro["basis"] or intro["branch"]):
            signatures.setdefault(signature, []).append(block)
    for repeated in signatures.values():
        if len(repeated) > 1:
            for block in repeated:
                block["flags"].append("repeated_analysis_signature_needs_review")
    for mention in mentions:
        basis_blocks = [
            block["analysis_id"]
            for block in blocks
            if mention["mention_id"] in block["basis_mention_ids"]
        ]
        containing = [
            block["analysis_id"]
            for block in blocks
            if block["start_offset"] <= mention["start_offset"] < block["end_offset"]
        ]
        mention.update(
            analysis_ids=basis_blocks or containing,
            role_candidate="analysis_basis_candidate"
            if basis_blocks
            else "within_analysis_mention"
            if containing
            else "unclassified_mention",
            original_xml_tags=source.tags(
                mention["start_offset"], mention["end_offset"]
            ),
            review_status=REVIEW_STATUS,
        )
    return blocks, elements, mentions


def case_flags(source: Source, blocks: list[dict[str, Any]]) -> list[str]:
    if blocks:
        return []
    flags = ["no_analysis_candidates_detected"]
    if re.search(r"^\s*petikan\s*$", source.body, re.I | re.M):
        flags.append("source_identifies_as_petikan")
    if re.search(r"\bunsur\b", source.body, re.I):
        flags.append("element_wording_without_analysis_candidate")
    return flags


def validate_index(
    source: Source,
    blocks: list[dict[str, Any]],
    elements: list[dict[str, Any]],
    mentions: list[dict[str, Any]],
) -> None:
    """Check source coordinates and membership; this does not verify interpretation."""
    by_id = {block["analysis_id"]: block for block in blocks}
    for row in blocks + elements + mentions:
        anchor = source.anchor(row["start_offset"], row["end_offset"])
        if any(row[key] != value for key, value in anchor.items()):
            raise ValueError("inconsistent source coordinates")
    for element in elements:
        block = by_id[element["analysis_id"]]
        if (
            not block["start_offset"]
            <= element["start_offset"]
            < element["end_offset"]
            <= block["end_offset"]
        ):
            raise ValueError("element span is outside its analysis block")
    for mention in mentions:
        if (
            source.text[mention["start_offset"] : mention["end_offset"]].strip()
            != mention["citation_text"]
        ):
            raise ValueError("citation text differs from its source slice")
        if any(identifier not in by_id for identifier in mention["analysis_ids"]):
            raise ValueError("unresolved analysis reference")
