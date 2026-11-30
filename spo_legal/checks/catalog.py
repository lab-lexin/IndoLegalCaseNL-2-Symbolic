"""Every translation check, by step, with what it means, an example, and what happens.

This is the readable index of ``checks/``. ``scripts/render_checks_doc.py`` turns
it into ``docs/CHECKS.md`` and refuses to run when a check code raised in a
step's modules is missing here (or listed here but raised nowhere), so this
file cannot drift from the code. Nothing imports it at run time.

Kinds (see ``policy.py``):

- ``STRUCTURAL`` 🛑: the step stops (or, at the final SR, the SR is a candidate);
- ``DROP`` 🔧: only the broken unit or entry is removed, the rest continues;
- ``REPAIR`` 🔧: code fixes the data exactly and records what it did;
- ``DIAGNOSTIC`` 📝: nothing changes, the finding is recorded for analysis.

In strict mode every 🔧 and 📝 stops instead (debugging only).
"""

from __future__ import annotations

from dataclasses import dataclass, field

STRUCTURAL, DROP, REPAIR, DIAGNOSTIC = "structural", "drop", "repair", "diagnostic"


@dataclass(frozen=True)
class Check:
    code: str
    kind: str
    means: str     # what the check looks at, with a concrete example
    effect: str = ""  # what code does when it fails (repairs, special cases)
    raised_by_name: bool = True  # False: the code is passed through a variable


@dataclass(frozen=True)
class Step:
    name: str
    stages: str              # saved stage IDs
    used_by: str             # configurations
    modules: tuple[str, ...]  # under spo_legal/checks/
    reads: str               # the order the response is read in
    checks: tuple[Check, ...] = field(default_factory=tuple)


S, D, R, N = STRUCTURAL, DROP, REPAIR, DIAGNOSTIC

STEPS: tuple[Step, ...] = (
    Step(
        "Inputs (before any model call)", "`input`", "all", ("inputs/packet.py", "inputs/prepared.py"),
        "Our own data, not model output: the packet must match its source, the prepared "
        "sections must partition the selected passages. Every failure is 🛑.",
        (
            Check("invalid_selection_manifest", S, "The manifest is not an object with a non-empty `entries` list."),
            Check("invalid_manifest_entry", S, "A manifest entry is not an object with a `packet_path`."),
            Check("invalid_or_duplicate_manifest_id", S, "Two manifest entries share a packet ID."),
            Check("manifest_packet_mismatch", S, "The entry's packet ID, case ID, source path/hash or line range differ from the packet."),
            Check("invalid_packet", S, "The packet is not a JSON object."),
            Check("invalid_source_descriptor", S, "The packet's source path or hash is missing."),
            Check("source_unavailable", S, "The source XML named by the packet cannot be read."),
            Check("source_hash_mismatch", S, "The source file changed since the packet was made."),
            Check("invalid_packet_passages", S, "The packet's `passages` is missing or empty, or a passage is not an object."),
            Check("invalid_passage", S, "A passage is not a JSON object."),
            Check("invalid_or_duplicate_passage_id", S, "Two passages share an ID, e.g. two `p101`."),
            Check("invalid_slice_coordinates", S, "A passage's `line`, `column_start` or `column_end` is not a whole number."),
            Check("slice_out_of_range", S, "A passage's line or columns fall outside the source."),
            Check("source_text_mismatch", S, "A passage's text is not the exact source slice it names."),
            Check("invalid_packet_passage_id", S, "A translator-input passage ID is empty or repeated."),
            Check("invalid_packet_passage_text", S, "A translator-input passage text is empty or not a string."),
            Check("missing_analysis_structure", S, "The packet has no article/element analyses."),
            Check("invalid_analysis", S, "An analysis is not a JSON object."),
            Check("duplicate_scope_id", S, "Two analyses or elements share an ID."),
            Check("invalid_article_labels", S, "An analysis's `articles` is not a list of strings."),
            Check("invalid_elements", S, "An analysis's elements are not a list."),
            Check("invalid_element", S, "An element is not a JSON object."),
            Check("empty_element_scope", S, "An element owns no passages."),
            Check("invalid_scope_membership", S, "A scope's passage list is not a list of IDs."),
            Check("unknown_scope_passage", S, "A scope names a passage the packet does not select."),
            Check("duplicate_scope_passage", S, "A scope lists the same passage twice."),
            Check("unordered_or_overlapping_elements", S, "Elements overlap or are out of source order."),
            Check("incomplete_or_unordered_analysis_membership", S,
                  "The analyses do not cover every selected passage exactly once, in order."),
        ),
    ),
    Step(
        "Every model call: generation", "every stage", "all", ("generation/structured.py",),
        "Guards that watch the response while it streams, plus JSON parsing. They stop the "
        "case (🛑), because there is no complete output to check. Other generation "
        "failures (`output_limit_reached`, `incomplete_model_response`, "
        "`degenerate_whitespace`, `degenerate_repetition`, `degenerate_spo_repetition`, "
        "`degenerate_long_repetition`, `degenerate_sequential_ids`, "
        "`degenerate_reference_pattern`, prompt longer than the context, endpoint errors) "
        "are raised by the model adapters and listed in `execution/runners/case/failures.py`.",
        (
            Check("stream_duplicate_json_key", S,
                  "The model wrote the same key twice in one JSON object, e.g. `\"d_a1_u2_3\"` "
                  "twice in `trees`; usually the start of a loop."),
            Check("degenerate_counted_id_cycle", S,
                  "The model keeps emitting records whose IDs count up in a cycle "
                  "(`s_000101`, `s_000102`, ... with the same content)."),
        ),
    ),
    Step(
        "Every response: fields and IDs", "every stage", "all", ("fields.py",),
        "Shared helpers each step uses as it reads its response. A failure stops the step, "
        "except inside an `{id: label}` dictionary or a unit's tree, where only that entry or "
        "unit is dropped (see those steps).",
        (
            Check("expected_object", S, "A JSON object was expected, e.g. `\"new_objects\": []`."),
            Check("missing_fields", S, "A required field is absent, e.g. a Labels response "
                  "without `new_objects`."),
            Check("unexpected_fields", S, "An unknown field, e.g. a tree node "
                  "`{\"id\", \"edges\", \"label\"}`; the response schema normally prevents it."),
            Check("expected_string", S, "A text value is not a string, e.g. a relation `3`.",
                  "In an `{id: label}` dictionary: 🔧 the label is made from the ID."),
            Check("empty_string", S, "A text value is empty, e.g. a relation `\"\"`.",
                  "In an `{id: label}` dictionary: 🔧 the label is made from the ID "
                  "(`barang_bukti` → \"barang bukti\")."),
            Check("invalid_readable_id", R,
                  "IDs are lowercase words joined by `_`. `\"Unsur_ke Tiga\"` is fixed to "
                  "`unsur_ke_tiga`.",
                  "🔧 `id_normalized`. When spelling alone cannot fix it (`01_oktober_2016` "
                  "starts with a digit): the dictionary entry or the unit is dropped; elsewhere 🛑."),
            Check("expected_object_dictionary", S, "An `{id: label}` field is not a dictionary."),
            Check("duplicate_object_id", D, "Two keys become the same ID after normalising, "
                  "e.g. `Terdakwa` and `terdakwa`.", "🔧 the first is kept (`entry_dropped`)."),
            Check("expected_issues_array", R, "The optional `issues` comments are not a list.",
                  "🔧 the comments are dropped (`issues_dropped`)."),
            Check("invalid_issue", R, "An `issues` item is not a non-empty string.",
                  "🔧 that item is dropped (`issues_dropped`)."),
        ),
    ),
    Step(
        "Entities", "`translation_entities`",
        "a3, b1, c1 · a2, extra-a5 inside Entities+References",
        ("steps/entities.py",),
        "1 🛑 `entities` present · 2 each entry as an `{id: label}` dictionary (fields). "
        "Duplicate referents (two IDs for one person) are allowed: meaning is judged by "
        "the evaluation. The combined call (a2, extra-a5) first checks it has both `entities` and "
        "`passages` (`missing_fields`), then runs Entities, then References.",
    ),
    Step(
        "References", "`translation_references`",
        "a3, b1, c1 · a2, extra-a5 inside Entities+References",
        ("steps/references.py",),
        "1 🛑 `referents` and `passages` present · 2 `referents` as Entities · 3 each rewrite "
        "matched to its input passage **by ID** · 4 each rewritten passage: line breaks and "
        "`_unk_` count. `rewrite_audit.json` keeps a word diff for review.",
        (
            Check("expected_passages_array", S, "`passages` (or `context`) is not a list."),
            Check("changed_passage_count", R,
                  "The response has a different number of passages: input `p101, p102, p103`, "
                  "response `p101, p103`.",
                  "🔧 `matched_by_id`: `p102` keeps its original text; unknown or repeated IDs "
                  "are ignored. A malformed item is ignored (`passage_rewrite_ignored`).",
                  raised_by_name=False),
            Check("changed_passage_order_or_id", R,
                  "Same count, but other IDs or another order: `p103, p101, p102`.",
                  "🔧 `matched_by_id`: the input order is restored.",
                  raised_by_name=False),
            Check("changed_passage_line_breaks", N,
                  "A rewritten passage has different line breaks than the input passage."),
            Check("changed_unknown_marker_count", N,
                  "A rewritten passage has more or fewer `_unk_` (unreadable word) markers."),
        ),
    ),
    Step(
        "Division", "`translation_division`", "a2, a3, b1, c1, extra-a5",
        ("steps/division.py", "steps/source_alignment.py"),
        "1 🛑 one section per prepared section, same IDs and order · 2 each section has "
        "descriptions · 3 each description has text; its quoted excerpts are then located "
        "in the source (all 📝: the descriptions are used unchanged). Code assigns the "
        "unit IDs `d_<section>_<n>`. This report is computed once and reused by Unpack, "
        "Labels and the final `_unk_` diagnostic.",
        (
            Check("changed_section_count", S, "Division returned 3 sections for 4 prepared ones."),
            Check("changed_section_order_or_id", S, "Section 2 is `a1_u3` where `a1_u2` was prepared."),
            Check("empty_description_list", S, "A section has no descriptions."),
            Check("missing_fields", N, "A description has no `source_fragments`; it still "
                  "works, its source position is just unknown."),
            Check("duplicate_unit_id", S, "Two units share an ID (code assigns them, so this "
                  "means a code bug)."),
            Check("unit_id_is_semantic_id", S, "An entity ID equals a unit ID such as `d_a1_u2_3`."),
            Check("expected_source_fragments", N, "`source_fragments` is not a non-empty list."),
            Check("passage_in_other_section", N,
                  "An excerpt cites a passage outside its own section."),
            Check("invalid_occurrence", N, "`occurrence` is not a positive whole number."),
            Check("source_quote_not_found", N,
                  "The quoted text does not occur in the cited passage: `\"mengambil sepeda "
                  "motor\"` where the passage says `\"mengambil 1 unit sepeda motor\"`."),
            Check("nonconsecutive_unit_fragments", N,
                  "One description quotes passages `p101` and `p103`, skipping `p102`."),
            Check("gap_between_unit_fragments", N,
                  "Source text lies between two consecutive excerpts of one description."),
            Check("unordered_sibling_units", N, "Description 3 quotes text that comes before "
                  "description 2's text."),
            Check("overlapping_descriptions", N, "Two descriptions quote the same characters."),
            Check("passage_without_decomposition", N, "A selected passage is quoted by no description."),
            Check("description_source_gap", N, "Some source text is quoted by no description, "
                  "e.g. a final clause `serta menjualnya`."),
            Check("unknown_source_marker_uncovered", N,
                  "A `_unk_` in the source falls outside every description's excerpts."),
        ),
    ),
    Step(
        "Unpack", "`translation_unpacking` (b1: `translation_unpacking__<section>`)",
        "a3, b1, c1 (expansion), extra-a5 · a2 inside Unpack+Label · a1 inside Direct trees",
        ("steps/trees.py",),
        "1 🛑 `trees` is a dictionary · 2 trees matched to Division's units · 3 each unit's "
        "tree: shape and IDs, where an error drops **only that unit** (🔧 `unit_dropped`) · "
        "4 across units: references and cycles · 🛑 if no unit with content is left. IDs "
        "used but not yet labelled become `pending_objects` for Labels. The same checks "
        "run for a3, a2, b1 (each section, then the merged trees), c1 (draft and filled "
        "trees) and a1. b1: an ID two sections introduce is one object, as in a3.",
        (
            Check("expected_tree_dictionary", S, "`trees` is not a dictionary."),
            Check("changed_description_roots", R,
                  "Trees do not match Division's units. Real case c0032: Division made "
                  "`d_a1_u2_10`, Unpack wrote no tree for it. Real case c0065: Unpack added "
                  "`d_a1_u2_2_nested_event`.",
                  "🔧 `units_matched`: a missing unit stays with no statements "
                  "(`missing_units`); an extra tree is kept in the section its key names "
                  "(`a1_u2`), else dropped."),
            Check("invalid_tree_target", D, "An edge target is not an ID, node, `{value}`, "
                  "AND/OR or `null`, e.g. `[\"jumlah\", 3]`."),
            Check("invalid_tree_conjunction", D, "An AND/OR of targets has fewer than two "
                  "members: `{\"and\": [\"x\"]}`."),
            Check("expected_edges_array", D, "A node's `edges` is not a list."),
            Check("expected_relation_target_pair", D, "An edge is not `[relation, target]`."),
            Check("expected_content_expression", D, "A unit's content is not a node, `ref` or AND/OR."),
            Check("invalid_content_conjunction", D, "An AND/OR of contents has fewer than two members."),
            Check("description_id_is_semantic_id", D,
                  "A node uses a unit ID as an object: `[\"kemudian\", \"d_a1_u2_7\"]`."),
            Check("bare_root_content_reference", D,
                  "A unit's whole content is just `{\"ref\": ...}` to another unit."),
            Check("unknown_content_reference", D, "`{\"ref\": \"d_a1_u9_1\"}` names no unit."),
            Check("content_reference_in_other_section", D,
                  "A `ref` points at a unit of another section."),
            Check("content_reference_to_missing_unit", D, "A `ref` points at a unit with no tree."),
            Check("content_reference_to_heading", D, "A `ref` points at a heading unit "
                  "(tree `null`)."),
            Check("content_reference_to_dropped_unit", D,
                  "A `ref` points at a unit that was dropped; this unit is dropped too.",
                  raised_by_name=False),
            Check("cyclic_content_reference", D,
                  "Units `ref` each other in a circle: `u_1 → u_2 → u_1`.",
                  "🔧 the unit that closes the circle is dropped.",
                  raised_by_name=False),
            Check("duplicate_pending_target", D, "c1 draft only: one `{\"pending\": id}` slot "
                  "used twice."),
            Check("no_usable_units", S, "Every unit with content was missing or dropped, so "
                  "there is nothing to compile."),
        ),
    ),
    Step(
        "Draft and expansion (c1 only)", "`translation_unpacking_draft`, `translation_unpacking_expand`",
        "c1", ("steps/progressive.py",),
        "The draft trees are checked exactly as Unpack (with unit recovery). A tree may "
        "leave `{\"pending\": id}` slots, declared with a source excerpt; the expansion "
        "fills them. A slot's excerpt is checked like Division's (📝). The filled trees "
        "are then checked as Unpack again.",
        (
            Check("expected_pending_target_dictionary", R, "`pending_targets` is not a dictionary.",
                  "🔧 treated as `{}`; used slots are then declared without an excerpt."),
            Check("changed_pending_targets", R,
                  "Declared slots differ from the slots the kept trees use, e.g. `slot_1` "
                  "declared but never used.",
                  "🔧 an unused declaration is dropped; a used slot without one is declared "
                  "with no excerpt (`declared_without_excerpt`)."),
            Check("pending_target_in_other_unit", R, "A slot is declared for another unit than "
                  "the one using it.", "🔧 the unit using the slot is recorded (`unit_corrected`)."),
            Check("unknown_pending_source_passage", N, "A slot's excerpt cites an unknown passage."),
            Check("pending_source_outside_unit", N, "A slot's excerpt lies outside its unit's text."),
            Check("expected_expansion_dictionary", S, "`expansions` is not a dictionary."),
            Check("changed_expansion_targets", R, "The expansion fills other slots than declared.",
                  "🔧 an extra slot is ignored; a missing slot drops the unit that uses it."),
            Check("empty_expansion_target", R, "A slot is filled with `null`.",
                  "🔧 the unit that uses it is dropped."),
        ),
    ),
    Step(
        "Labels", "`translation_encoding` (the call once encoded SPOs)",
        "a3, b1, c1, extra-a5 · a2 inside Unpack+Label", ("steps/labels.py",),
        "1 🛑 `new_objects` present · 2 each entry as an `{id: label}` dictionary · 3 against "
        "what is known. a2's combined call first checks it has `trees` and `new_objects`, "
        "then runs Unpack, then Labels.",
        (
            Check("redeclared_object", R,
                  "A label for an existing entity: Entities gave `terdakwa` \"Terdakwa Andi "
                  "bin Sulaiman\", Labels returns `terdakwa: \"terdakwa\"`.",
                  "🔧 `existing_label_kept`."),
            Check("changed_pending_object_ids", R,
                  "A pending ID got no label: trees use `barang_bukti`, Labels omits it.",
                  "🔧 `label_from_id`: \"barang bukti\"."),
            Check("unused_object_labels", N, "A label for an ID no tree uses (kept, harmless)."),
        ),
    ),
    Step(
        "Direct trees (a1)", "`translation_tree`", "a1", ("steps/direct_trees.py",),
        "1 🛑 `objects` and `sections` present · 2 `objects` as an `{id: label}` dictionary · "
        "3 🛑 one section per prepared section, same IDs and order, each with trees · 4 each "
        "tree key (the model names its own units here) · 5 trees as Unpack · 6 🔧 IDs used "
        "without a label get one from the ID (`changed_pending_object_ids`, as Labels).",
        (
            Check("changed_section_count", S, "3 sections returned for 4 prepared ones."),
            Check("changed_section_order_or_id", S, "Section 2 is `a1_u3` where `a1_u2` was prepared."),
            Check("expected_nonempty_tree_dictionary", S, "A section's `trees` is empty or not a dictionary."),
            Check("duplicate_unit_id", D, "Two sections use the same tree key.",
                  "🔧 the later one is dropped."),
            Check("unit_id_is_semantic_id", D, "A tree key is also an object ID in `objects`.",
                  "🔧 that unit is dropped."),
            Check("no_usable_units", S, "No tree key was usable."),
        ),
    ),
    Step(
        "Assembly (code, after the last model call)", "`translation_assembly` (a1: inside `translation_tree`)",
        "a1, a2, a3, b1, c1, extra-a5", ("compilation.py", "final_sr/preservation.py", "final_sr/unknown_markers.py"),
        "Code compiles the kept trees into SPO statements and AND/OR groups, declares "
        "`{\"value\": text}` literals as objects, checks its own work, and assembles the "
        "fixed sections. A unit that fails to compile is dropped on its own.",
        (
            Check("empty_compiled_group", D, "An AND/OR would compile to an empty group."),
            Check("empty_conjunction_branch", D, "An AND/OR member is a node without edges, "
                  "so it yields no statement to combine."),
            Check("cyclic_content_reference", D, "A content `ref` cycle met while compiling "
                  "(normally already dropped by Unpack)."),
            Check("expected_id_number_value_or_null", S, "A compiled statement target is not "
                  "an ID, number, literal or `null` (the tree check prevents it)."),
            Check("nonfinite_number", S, "A numeric target is infinite or NaN."),
            Check("unpacking_content_not_preserved", N,
                  "Compiler self-check: a tree edge or AND/OR is missing from the compiled SR "
                  "(`tree_edge_not_encoded`, `tree_conjunction_not_encoded`). A failure is a "
                  "bug in `translation/compile/`, not a model error."),
            Check("tree_edge_not_encoded", N, "Detail of the self-check: one tree edge with no statement."),
            Check("tree_conjunction_not_encoded", N, "Detail of the self-check: one AND/OR with no group."),
            Check("unknown_marker_unrepresented", N,
                  "A unit's source text has `_unk_` but none of its statements or labels does."),
        ),
    ),
    Step(
        "Final SR (acceptance, every workflow)", "`translator` / `05_final`", "all",
        ("final_sr/repairs.py", "final_sr/structure.py", "final_sr/sections.py"),
        "First the repairs code can do exactly, then **one verdict**: the graph contract plus "
        "the prepared sections. A failed verdict keeps the SR as "
        "`05_final/candidate.json` (`failed_final_sr`): never reconstructed or judged. For "
        "tree workflows the SR is built by our compiler, so a verdict failure there means a "
        "code bug; only a0 writes its SR itself.",
        (
            Check("undeclared_reference", R,
                  "A statement names something nothing declares. a0 wrote `\"2 dua bagian\"` "
                  "where an ID belongs.",
                  "🔧 another spelling of a declared ID is respelled (`reference_respelled`); a "
                  "readable ID is declared with a label from the ID (`declared_as_object`); "
                  "free text becomes a literal object `value_2_dua_bagian` (`declared_as_literal`). "
                  "Strict mode: 🛑 candidate."),
            Check("changed_prepared_section_heading", R,
                  "a0 rewrote a heading: prepared \"Pasal 365 ayat (2) ... / Ad 2 unsur "
                  "mengambil barang ...\", SR \"Pasal 365 ayat (2) ... / dakwaan tun...\".",
                  "🔧 `prepared_heading_restored` when the section ID and position still match.",
                  raised_by_name=False),
            Check("changed_prepared_section_id", S, "A section's ID differs from the prepared one.",
                  raised_by_name=False),
            Check("changed_section_count", S, "The SR has another number of sections."),
            Check("expected_object", S, "The SR (or a record in it) is not a JSON object."),
            Check("expected_exact_core_fields", S, "The SR lacks `objects`/`sections` or has other fields."),
            Check("unexpected_schema_version", S, "The SR declares another schema version."),
            Check("expected_nonempty_array", S, "`sections` (or a group's members) is empty."),
            Check("expected_exact_section_fields", S, "A section is not `{id, heading, statements, groups}`."),
            Check("expected_nonempty_id", S, "A section, statement or group has no ID."),
            Check("duplicate_section_id", S, "Two sections share an ID."),
            Check("expected_nonempty_heading", S, "A section heading is empty."),
            Check("expected_array", S, "`statements` or `groups` is not a list."),
            Check("duplicate_id", S, "One ID names two things, e.g. two groups both `g_1`."),
            Check("expected_nonempty_label", S, "An object label is empty."),
            Check("expected_exact_statement_fields", S, "A statement is not `{id, spo}`."),
            Check("expected_three_item_array", S, "`spo` is not `[subject, predicate, object]`."),
            Check("expected_id", S, "A subject is not an ID."),
            Check("expected_nonempty_relation", S, "A predicate is empty."),
            Check("expected_id_number_or_null", S, "An object position is not an ID, number or `null`."),
            Check("nonfinite_number", S, "An object position is an infinite number."),
            Check("expected_exact_group_fields", S, "A group is not `{id, operator, members}`."),
            Check("expected_AND_or_OR", S, "A group's operator is not `AND` or `OR`."),
            Check("expected_ids", S, "A group member is not an ID."),
            Check("duplicate_member", S, "A group lists the same member twice."),
            Check("expected_statement_or_group_reference", S,
                  "A group member is an object, not a statement or group."),
            Check("cyclic_statement_or_group_reference", S, "Statements/groups refer to each "
                  "other in a circle."),
            Check("invalid_representation", S, "A saved SR cannot be read (reconstruction input)."),
        ),
    ),
    Step(
        "Reconstruction (succeeded cases only)", "`verbalizer`", "all, when reconstruction is on",
        ("reconstruction.py",),
        "1 🛑 a valid block per element, in the SR's order (else no reconstruction and no "
        "judgment) · 2 📝 `_unk_` kept.",
        (
            Check("invalid_reconstruction_json", S, "The verbalizer response is not JSON.",
                  raised_by_name=False),
            Check("invalid_reconstruction_blocks", S, "The response is not `{\"blocks\": [...]}`.",
                  raised_by_name=False),
            Check("changed_reconstruction_element_ids_or_order", S,
                  "Blocks name other elements, or another order, than the SR.", raised_by_name=False),
            Check("unknown_marker_not_preserved", N,
                  "An element's SR content has `_unk_` but its sentences do not; recorded in "
                  "`run.json` as `reconstruction_diagnostics`, the judge still runs.",
                  raised_by_name=False),
        ),
    ),
)

# Which steps each configuration runs, in order.
FLOWS = {
    "a0 `direct`": ("Direct SR (model writes the SR)", "Final SR"),
    "a1 `direct_compiled`": ("Direct trees", "Assembly", "Final SR"),
    "a2 `staged_core`": ("Entities+References", "Division", "Unpack+Labels", "Assembly", "Final SR"),
    "a3 `staged`": ("Entities", "References", "Division", "Unpack", "Labels", "Assembly", "Final SR"),
    "b1 `staged_element`": ("Entities", "References", "Division", "Unpack × each section (earlier sections' IDs listed)",
                            "Labels", "Assembly", "Final SR"),
    "c1 `staged_progressive`": ("Entities", "References", "Division", "Draft", "Expansion (if slots)",
                                "Labels", "Assembly", "Final SR"),
    "extra-a5 `staged_coreference`": ("Entities+References", "Division", "Unpack", "Labels",
                                      "Assembly", "Final SR"),
}
