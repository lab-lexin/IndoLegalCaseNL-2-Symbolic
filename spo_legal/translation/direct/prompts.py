"""Compose common semantic instructions with one explicit response endpoint."""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.prompts.common import (
    PROMPT_STYLES,
    CompiledPrompt,
    digest,
    json_block,
    load_template,
)
from spo_legal.prompts.examples import load_example_pairs, render_examples
from spo_legal.representation.schema import (
    SECTION_SCHEMA_VERSION,
    provider_schema,
    semantic_core,
)
from spo_legal.translation.checks.structure import (
    issues,
    object_labels,
    readable_id,
    record,
    require,
    string,
)
from spo_legal.translation.checks.trees import inspect_trees
from spo_legal.translation.shared.prepared import (
    model_input,
    select_prepared_input,
)


def _check_example(pair: dict, target: str) -> None:
    """Check the endpoint's own input/output contract without running another route."""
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
        report = inspect_trees(
            {"trees": trees}, root_sections=owners, objects=output["objects"],
        )
        require(not report["pending_objects"], "missing_example_object_labels")


def load_examples(target: str = "sr") -> tuple[list[dict], str, dict[str, str]]:
    """Each direct endpoint owns independently readable input/output examples."""
    if target not in {"sr", "trees"}:
        raise InputError("invalid_single_call_prompt_options")
    pairs, file_hash, hashes = load_example_pairs(
        __package__, f"examples_{target}.json",
    )
    for pair in pairs:
        _check_example(pair, target)
    return pairs, file_hash, hashes


def compile_single_call(
    packet, *, target: str, style: str, version: str,
) -> CompiledPrompt:
    """One coherent procedure, one target schema, and no exposed reasoning trace."""
    if target not in {"trees", "sr"} or style not in PROMPT_STYLES:
        raise InputError("invalid_single_call_prompt_options")
    selected = select_prepared_input(packet)
    instructions, _ = load_template(__package__, "instructions.md")
    contract, _ = load_template(__package__, f"response_{target}.md")
    instructions += "\n\n" + contract
    blocks, pairs, hashes, examples_hash = [], [], {}, None
    if style == "few-shot":
        pairs, examples_hash, hashes = load_examples(target)
        blocks.append(render_examples(pairs))
    blocks.append("# Actual input\n\n" + json_block(model_input(selected)))
    if target == "trees":
        from spo_legal.translation.direct.compile_response import response_schema

        schema, schema_version = response_schema(), None
    else:
        schema = provider_schema(SECTION_SCHEMA_VERSION)
        schema_version = SECTION_SCHEMA_VERSION
    return CompiledPrompt(
        instructions=instructions, user_payload="\n\n".join(blocks) + "\n",
        version=version, template_sha256=digest(instructions), style=style,
        example_ids=tuple(pair["id"] for pair in pairs), examples_sha256=examples_hash,
        example_hashes=tuple(hashes.items()), schema_version=schema_version,
        response_schema=schema, response_contract=f"single_call_{target}_v1",
    )


TRANSLATOR_PROMPT_VERSION = "0.12"
TRANSLATOR_SCHEMA_VERSION = SECTION_SCHEMA_VERSION


def compile_translator(packet, *, style: str = "few-shot") -> CompiledPrompt:
    return compile_single_call(
        packet, target="sr", style=style, version=TRANSLATOR_PROMPT_VERSION,
    )
