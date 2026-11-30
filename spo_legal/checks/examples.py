"""Demonstration files: pair fields, unique IDs and each direct endpoint's own contract.

These run while a prompt is compiled, before any request is sent.
"""

from __future__ import annotations

from spo_legal.checks.fields import issues, object_labels, readable_id, record, string
from spo_legal.checks.final_sr.structure import semantic_core
from spo_legal.checks.policy import require
from spo_legal.checks.steps.trees import inspect_trees
from spo_legal.errors import InputError


def check_example_pairs(pairs: list[dict]) -> None:
    """Every selected view has id/principle/guidance text and input/output objects."""
    seen = set()
    for pair in pairs:
        if not isinstance(pair, dict) or set(pair) != {
            "id", "principle", "guidance", "input", "output",
        }:
            raise InputError("invalid_example_pair")
        for field in ("id", "principle", "guidance"):
            if not isinstance(pair[field], str) or not pair[field].strip():
                raise InputError(f"invalid_example_{field}")
        identifier = pair["id"]
        if identifier in seen:
            raise InputError("duplicate_example_id")
        if not all(isinstance(pair[field], dict) for field in ("input", "output")):
            raise InputError("invalid_example_pair")
        seen.add(identifier)


def check_direct_example(pair: dict, target: str) -> None:
    """Check a direct endpoint's demonstration without running another route."""
    record(pair["input"], {"sections"}, set(), "$example.input")
    sections = pair["input"]["sections"]
    require(isinstance(sections, list) and bool(sections), "invalid_example_sections")
    section_ids, passage_ids = set(), set()
    for section in sections:
        record(section, {"id", "heading", "passages"}, set(), "$example.input.sections[]")
        for field in ("id", "heading"):
            string(section[field], "$example.input.sections[]." + field)
        require(section["id"] not in section_ids, "duplicate_example_section")
        section_ids.add(section["id"])
        require(isinstance(section["passages"], list) and bool(section["passages"]),
                "invalid_example_passages")
        for passage in section["passages"]:
            record(passage, {"id", "text"}, set(), "$example.input.passages[]")
            string(passage["id"], "$example.input.passages[].id")
            string(passage["text"], "$example.input.passages[].text")
            require(passage["id"] not in passage_ids, "duplicate_example_passage")
            passage_ids.add(passage["id"])

    output = pair["output"]
    if target == "sr":
        semantic_core(output)
    else:
        record(output, {"objects", "sections"}, {"issues"}, "$example.output")
        object_labels(output["objects"])
        issues(output)
    require(
        isinstance(output["sections"], list)
        and len(output["sections"]) == len(sections),
        "changed_example_sections",
    )
    trees, owners = {}, {}
    for source, result in zip(sections, output["sections"]):
        require(isinstance(result, dict) and result.get("id") == source["id"],
                "changed_example_sections")
        if target == "sr":
            require(result["heading"] == source["heading"], "changed_example_sections")
        else:
            record(result, {"id", "trees"}, set(), "$example.output.sections[]")
            require(isinstance(result["trees"], dict) and bool(result["trees"]),
                    "invalid_example_trees")
            for identifier, tree in result["trees"].items():
                require(identifier not in trees, "duplicate_example_root")
                require(identifier not in output["objects"], "unit_id_is_semantic_id")
                readable_id(identifier, "$example.output.sections[].trees")
                trees[identifier], owners[identifier] = tree, source["id"]
    if target == "trees":
        _, report = inspect_trees(
            {"trees": trees}, root_sections=owners, objects=output["objects"],
        )
        require(not report["pending_objects"], "missing_example_object_labels")
