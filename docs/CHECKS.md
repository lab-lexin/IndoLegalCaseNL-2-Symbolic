# Checks

Every translation check, by step: what it means, a real or typical example, and
what happens when it fails. Generated from [`spo_legal/checks/catalog.py`](../spo_legal/checks/catalog.py), verified against the code. Regenerate with
`python -X utf8 scripts/render_checks_doc.py`.

## The kinds of check

| Kind | Call in the code | Observe mode (default) | Strict mode (debugging) |
| --- | --- | --- | --- |
| 🛑 stop | `require` | the step stops, later steps are `blocked`; at the final SR the SR is kept as a candidate | same |
| 🔧 drop unit/entry | `require` inside a unit, then `repair_failure` | only that unit or dictionary entry is removed; the rest continues | the step stops |
| 🔧 repair | `repair` | code fixes the data exactly and records what it did | the step stops |
| 📝 diagnostic | `diagnose` | nothing changes; the finding is recorded | the step stops |
| not checked | `skip_check` | recorded: the check's input was unavailable | same |

A repair *changes* what the next step receives; a diagnostic never changes anything.
Each step's `validation.json` lists its `errors` (🛑), `repairs` (🔧), `diagnostics`
(📝) and `skipped_checks`, and a `status`: `passed`, `passed_with_findings`, `failed`,
`blocked`, `skipped` or, for an invalid graph, `graph_invalid`.

Repairs and diagnostics never reject an SR. Only the final-SR verdict does. Meaning
(omissions, wrong roles, merged referents) is judged by the evaluation, after
reconstruction.

## Outcomes

| Outcome | When | Reconstructed and judged |
| --- | --- | --- |
| `succeeded` | a valid SR, no repairs or diagnostics | yes |
| `succeeded_with_findings` | a valid SR; `translation_report` counts `repair_count` and `diagnostic_count` | yes |
| `failed_no_sr` | a 🛑 stopped a step (or generation failed) before an SR existed | no |
| `failed_final_sr` | the final-SR verdict failed; `05_final/candidate.json` | no |
| `accepted_after_correction` | a0 with the optional LLM reference correction enabled | yes |

## Which steps each configuration runs

| Configuration | Steps, in order |
| --- | --- |
| a0 `direct` | Direct SR (model writes the SR) → Final SR |
| a1 `direct_compiled` | Direct trees → Assembly → Final SR |
| a2 `staged_core` | Entities+References → Division → Unpack+Labels → Assembly → Final SR |
| a3 `staged` | Entities → References → Division → Unpack → Labels → Assembly → Final SR |
| b1 `staged_element` | Entities → References → Division → Unpack × each section (earlier sections' IDs listed) → Labels → Assembly → Final SR |
| c1 `staged_progressive` | Entities → References → Division → Draft → Expansion (if slots) → Labels → Assembly → Final SR |
| extra-a5 `staged_coreference` | Entities+References → Division → Unpack → Labels → Assembly → Final SR |

Combined calls run the checks of both steps one after the other: Entities+References
(a2, extra-a5) runs Entities then References; a2's Unpack+Labels runs Unpack then
Labels. The same step's checks are identical in every configuration that uses it.

## Checks by step

### 0. Inputs (before any model call)

**Saved stage:** `input` · **Used by:** all · **Code:** [`inputs/packet.py`](../spo_legal/checks/inputs/packet.py), [`inputs/prepared.py`](../spo_legal/checks/inputs/prepared.py)

**Read top to bottom:** Our own data, not model output: the packet must match its source, the prepared sections must partition the selected passages. Every failure is 🛑.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `invalid_selection_manifest` | 🛑 stop | The manifest is not an object with a non-empty `entries` list. | — |
| `invalid_manifest_entry` | 🛑 stop | A manifest entry is not an object with a `packet_path`. | — |
| `invalid_or_duplicate_manifest_id` | 🛑 stop | Two manifest entries share a packet ID. | — |
| `manifest_packet_mismatch` | 🛑 stop | The entry's packet ID, case ID, source path/hash or line range differ from the packet. | — |
| `invalid_packet` | 🛑 stop | The packet is not a JSON object. | — |
| `invalid_source_descriptor` | 🛑 stop | The packet's source path or hash is missing. | — |
| `source_unavailable` | 🛑 stop | The source XML named by the packet cannot be read. | — |
| `source_hash_mismatch` | 🛑 stop | The source file changed since the packet was made. | — |
| `invalid_packet_passages` | 🛑 stop | The packet's `passages` is missing or empty, or a passage is not an object. | — |
| `invalid_passage` | 🛑 stop | A passage is not a JSON object. | — |
| `invalid_or_duplicate_passage_id` | 🛑 stop | Two passages share an ID, e.g. two `p101`. | — |
| `invalid_slice_coordinates` | 🛑 stop | A passage's `line`, `column_start` or `column_end` is not a whole number. | — |
| `slice_out_of_range` | 🛑 stop | A passage's line or columns fall outside the source. | — |
| `source_text_mismatch` | 🛑 stop | A passage's text is not the exact source slice it names. | — |
| `invalid_packet_passage_id` | 🛑 stop | A translator-input passage ID is empty or repeated. | — |
| `invalid_packet_passage_text` | 🛑 stop | A translator-input passage text is empty or not a string. | — |
| `missing_analysis_structure` | 🛑 stop | The packet has no article/element analyses. | — |
| `invalid_analysis` | 🛑 stop | An analysis is not a JSON object. | — |
| `duplicate_scope_id` | 🛑 stop | Two analyses or elements share an ID. | — |
| `invalid_article_labels` | 🛑 stop | An analysis's `articles` is not a list of strings. | — |
| `invalid_elements` | 🛑 stop | An analysis's elements are not a list. | — |
| `invalid_element` | 🛑 stop | An element is not a JSON object. | — |
| `empty_element_scope` | 🛑 stop | An element owns no passages. | — |
| `invalid_scope_membership` | 🛑 stop | A scope's passage list is not a list of IDs. | — |
| `unknown_scope_passage` | 🛑 stop | A scope names a passage the packet does not select. | — |
| `duplicate_scope_passage` | 🛑 stop | A scope lists the same passage twice. | — |
| `unordered_or_overlapping_elements` | 🛑 stop | Elements overlap or are out of source order. | — |
| `incomplete_or_unordered_analysis_membership` | 🛑 stop | The analyses do not cover every selected passage exactly once, in order. | — |

### 1. Every model call: generation

**Saved stage:** every stage · **Used by:** all · **Code:** [`generation/structured.py`](../spo_legal/checks/generation/structured.py)

**Read top to bottom:** Guards that watch the response while it streams, plus JSON parsing. They stop the case (🛑), because there is no complete output to check. Other generation failures (`output_limit_reached`, `incomplete_model_response`, `degenerate_whitespace`, `degenerate_repetition`, `degenerate_spo_repetition`, `degenerate_long_repetition`, `degenerate_sequential_ids`, `degenerate_reference_pattern`, prompt longer than the context, endpoint errors) are raised by the model adapters and listed in `execution/runners/case/failures.py`.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `stream_duplicate_json_key` | 🛑 stop | The model wrote the same key twice in one JSON object, e.g. `"d_a1_u2_3"` twice in `trees`; usually the start of a loop. | — |
| `degenerate_counted_id_cycle` | 🛑 stop | The model keeps emitting records whose IDs count up in a cycle (`s_000101`, `s_000102`, ... with the same content). | — |

### 2. Every response: fields and IDs

**Saved stage:** every stage · **Used by:** all · **Code:** [`fields.py`](../spo_legal/checks/fields.py)

**Read top to bottom:** Shared helpers each step uses as it reads its response. A failure stops the step, except inside an `{id: label}` dictionary or a unit's tree, where only that entry or unit is dropped (see those steps).

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `expected_object` | 🛑 stop | A JSON object was expected, e.g. `"new_objects": []`. | — |
| `missing_fields` | 🛑 stop | A required field is absent, e.g. a Labels response without `new_objects`. | — |
| `unexpected_fields` | 🛑 stop | An unknown field, e.g. a tree node `{"id", "edges", "label"}`; the response schema normally prevents it. | — |
| `expected_string` | 🛑 stop | A text value is not a string, e.g. a relation `3`. | In an `{id: label}` dictionary: 🔧 the label is made from the ID. |
| `empty_string` | 🛑 stop | A text value is empty, e.g. a relation `""`. | In an `{id: label}` dictionary: 🔧 the label is made from the ID (`barang_bukti` → "barang bukti"). |
| `invalid_readable_id` | 🔧 repair | IDs are lowercase words joined by `_`. `"Unsur_ke Tiga"` is fixed to `unsur_ke_tiga`. | 🔧 `id_normalized`. When spelling alone cannot fix it (`01_oktober_2016` starts with a digit): the dictionary entry or the unit is dropped; elsewhere 🛑. |
| `expected_object_dictionary` | 🛑 stop | An `{id: label}` field is not a dictionary. | — |
| `duplicate_object_id` | 🔧 drop unit/entry | Two keys become the same ID after normalising, e.g. `Terdakwa` and `terdakwa`. | 🔧 the first is kept (`entry_dropped`). |
| `expected_issues_array` | 🔧 repair | The optional `issues` comments are not a list. | 🔧 the comments are dropped (`issues_dropped`). |
| `invalid_issue` | 🔧 repair | An `issues` item is not a non-empty string. | 🔧 that item is dropped (`issues_dropped`). |

### 3. Entities

**Saved stage:** `translation_entities` · **Used by:** a3, b1, c1 · a2, extra-a5 inside Entities+References · **Code:** [`steps/entities.py`](../spo_legal/checks/steps/entities.py)

**Read top to bottom:** 1 🛑 `entities` present · 2 each entry as an `{id: label}` dictionary (fields). Duplicate referents (two IDs for one person) are allowed: meaning is judged by the evaluation. The combined call (a2, extra-a5) first checks it has both `entities` and `passages` (`missing_fields`), then runs Entities, then References.

No checks of its own beyond the shared field checks.

### 4. References

**Saved stage:** `translation_references` · **Used by:** a3, b1, c1 · a2, extra-a5 inside Entities+References · **Code:** [`steps/references.py`](../spo_legal/checks/steps/references.py)

**Read top to bottom:** 1 🛑 `referents` and `passages` present · 2 `referents` as Entities · 3 each rewrite matched to its input passage **by ID** · 4 each rewritten passage: line breaks and `_unk_` count. `rewrite_audit.json` keeps a word diff for review.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `expected_passages_array` | 🛑 stop | `passages` (or `context`) is not a list. | — |
| `changed_passage_count` | 🔧 repair | The response has a different number of passages: input `p101, p102, p103`, response `p101, p103`. | 🔧 `matched_by_id`: `p102` keeps its original text; unknown or repeated IDs are ignored. A malformed item is ignored (`passage_rewrite_ignored`). |
| `changed_passage_order_or_id` | 🔧 repair | Same count, but other IDs or another order: `p103, p101, p102`. | 🔧 `matched_by_id`: the input order is restored. |
| `changed_passage_line_breaks` | 📝 diagnostic | A rewritten passage has different line breaks than the input passage. | — |
| `changed_unknown_marker_count` | 📝 diagnostic | A rewritten passage has more or fewer `_unk_` (unreadable word) markers. | — |

### 5. Division

**Saved stage:** `translation_division` · **Used by:** a2, a3, b1, c1, extra-a5 · **Code:** [`steps/division.py`](../spo_legal/checks/steps/division.py), [`steps/source_alignment.py`](../spo_legal/checks/steps/source_alignment.py)

**Read top to bottom:** 1 🛑 one section per prepared section, same IDs and order · 2 each section has descriptions · 3 each description has text; its quoted excerpts are then located in the source (all 📝: the descriptions are used unchanged). Code assigns the unit IDs `d_<section>_<n>`. This report is computed once and reused by Unpack, Labels and the final `_unk_` diagnostic.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `changed_section_count` | 🛑 stop | Division returned 3 sections for 4 prepared ones. | — |
| `changed_section_order_or_id` | 🛑 stop | Section 2 is `a1_u3` where `a1_u2` was prepared. | — |
| `empty_description_list` | 🛑 stop | A section has no descriptions. | — |
| `missing_fields` | 📝 diagnostic | A description has no `source_fragments`; it still works, its source position is just unknown. | — |
| `duplicate_unit_id` | 🛑 stop | Two units share an ID (code assigns them, so this means a code bug). | — |
| `unit_id_is_semantic_id` | 🛑 stop | An entity ID equals a unit ID such as `d_a1_u2_3`. | — |
| `expected_source_fragments` | 📝 diagnostic | `source_fragments` is not a non-empty list. | — |
| `passage_in_other_section` | 📝 diagnostic | An excerpt cites a passage outside its own section. | — |
| `invalid_occurrence` | 📝 diagnostic | `occurrence` is not a positive whole number. | — |
| `source_quote_not_found` | 📝 diagnostic | The quoted text does not occur in the cited passage: `"mengambil sepeda motor"` where the passage says `"mengambil 1 unit sepeda motor"`. | — |
| `nonconsecutive_unit_fragments` | 📝 diagnostic | One description quotes passages `p101` and `p103`, skipping `p102`. | — |
| `gap_between_unit_fragments` | 📝 diagnostic | Source text lies between two consecutive excerpts of one description. | — |
| `unordered_sibling_units` | 📝 diagnostic | Description 3 quotes text that comes before description 2's text. | — |
| `overlapping_descriptions` | 📝 diagnostic | Two descriptions quote the same characters. | — |
| `passage_without_decomposition` | 📝 diagnostic | A selected passage is quoted by no description. | — |
| `description_source_gap` | 📝 diagnostic | Some source text is quoted by no description, e.g. a final clause `serta menjualnya`. | — |
| `unknown_source_marker_uncovered` | 📝 diagnostic | A `_unk_` in the source falls outside every description's excerpts. | — |

### 6. Unpack

**Saved stage:** `translation_unpacking` (b1: `translation_unpacking__<section>`) · **Used by:** a3, b1, c1 (expansion), extra-a5 · a2 inside Unpack+Label · a1 inside Direct trees · **Code:** [`steps/trees.py`](../spo_legal/checks/steps/trees.py)

**Read top to bottom:** 1 🛑 `trees` is a dictionary · 2 trees matched to Division's units · 3 each unit's tree: shape and IDs, where an error drops **only that unit** (🔧 `unit_dropped`) · 4 across units: references and cycles · 🛑 if no unit with content is left. IDs used but not yet labelled become `pending_objects` for Labels. The same checks run for a3, a2, b1 (each section, then the merged trees), c1 (draft and filled trees) and a1. b1: an ID two sections introduce is one object, as in a3.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `expected_tree_dictionary` | 🛑 stop | `trees` is not a dictionary. | — |
| `changed_description_roots` | 🔧 repair | Trees do not match Division's units. Real case c0032: Division made `d_a1_u2_10`, Unpack wrote no tree for it. Real case c0065: Unpack added `d_a1_u2_2_nested_event`. | 🔧 `units_matched`: a missing unit stays with no statements (`missing_units`); an extra tree is kept in the section its key names (`a1_u2`), else dropped. |
| `invalid_tree_target` | 🔧 drop unit/entry | An edge target is not an ID, node, `{value}`, AND/OR or `null`, e.g. `["jumlah", 3]`. | — |
| `invalid_tree_conjunction` | 🔧 drop unit/entry | An AND/OR of targets has fewer than two members: `{"and": ["x"]}`. | — |
| `expected_edges_array` | 🔧 drop unit/entry | A node's `edges` is not a list. | — |
| `expected_relation_target_pair` | 🔧 drop unit/entry | An edge is not `[relation, target]`. | — |
| `expected_content_expression` | 🔧 drop unit/entry | A unit's content is not a node, `ref` or AND/OR. | — |
| `invalid_content_conjunction` | 🔧 drop unit/entry | An AND/OR of contents has fewer than two members. | — |
| `description_id_is_semantic_id` | 🔧 drop unit/entry | A node uses a unit ID as an object: `["kemudian", "d_a1_u2_7"]`. | — |
| `bare_root_content_reference` | 🔧 drop unit/entry | A unit's whole content is just `{"ref": ...}` to another unit. | — |
| `unknown_content_reference` | 🔧 drop unit/entry | `{"ref": "d_a1_u9_1"}` names no unit. | — |
| `content_reference_in_other_section` | 🔧 drop unit/entry | A `ref` points at a unit of another section. | — |
| `content_reference_to_missing_unit` | 🔧 drop unit/entry | A `ref` points at a unit with no tree. | — |
| `content_reference_to_heading` | 🔧 drop unit/entry | A `ref` points at a heading unit (tree `null`). | — |
| `content_reference_to_dropped_unit` | 🔧 drop unit/entry | A `ref` points at a unit that was dropped; this unit is dropped too. | — |
| `cyclic_content_reference` | 🔧 drop unit/entry | Units `ref` each other in a circle: `u_1 → u_2 → u_1`. | 🔧 the unit that closes the circle is dropped. |
| `duplicate_pending_target` | 🔧 drop unit/entry | c1 draft only: one `{"pending": id}` slot used twice. | — |
| `no_usable_units` | 🛑 stop | Every unit with content was missing or dropped, so there is nothing to compile. | — |

### 7. Draft and expansion (c1 only)

**Saved stage:** `translation_unpacking_draft`, `translation_unpacking_expand` · **Used by:** c1 · **Code:** [`steps/progressive.py`](../spo_legal/checks/steps/progressive.py)

**Read top to bottom:** The draft trees are checked exactly as Unpack (with unit recovery). A tree may leave `{"pending": id}` slots, declared with a source excerpt; the expansion fills them. A slot's excerpt is checked like Division's (📝). The filled trees are then checked as Unpack again.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `expected_pending_target_dictionary` | 🔧 repair | `pending_targets` is not a dictionary. | 🔧 treated as `{}`; used slots are then declared without an excerpt. |
| `changed_pending_targets` | 🔧 repair | Declared slots differ from the slots the kept trees use, e.g. `slot_1` declared but never used. | 🔧 an unused declaration is dropped; a used slot without one is declared with no excerpt (`declared_without_excerpt`). |
| `pending_target_in_other_unit` | 🔧 repair | A slot is declared for another unit than the one using it. | 🔧 the unit using the slot is recorded (`unit_corrected`). |
| `unknown_pending_source_passage` | 📝 diagnostic | A slot's excerpt cites an unknown passage. | — |
| `pending_source_outside_unit` | 📝 diagnostic | A slot's excerpt lies outside its unit's text. | — |
| `expected_expansion_dictionary` | 🛑 stop | `expansions` is not a dictionary. | — |
| `changed_expansion_targets` | 🔧 repair | The expansion fills other slots than declared. | 🔧 an extra slot is ignored; a missing slot drops the unit that uses it. |
| `empty_expansion_target` | 🔧 repair | A slot is filled with `null`. | 🔧 the unit that uses it is dropped. |

### 8. Labels

**Saved stage:** `translation_encoding` (the call once encoded SPOs) · **Used by:** a3, b1, c1, extra-a5 · a2 inside Unpack+Label · **Code:** [`steps/labels.py`](../spo_legal/checks/steps/labels.py)

**Read top to bottom:** 1 🛑 `new_objects` present · 2 each entry as an `{id: label}` dictionary · 3 against what is known. a2's combined call first checks it has `trees` and `new_objects`, then runs Unpack, then Labels.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `redeclared_object` | 🔧 repair | A label for an existing entity: Entities gave `terdakwa` "Terdakwa Andi bin Sulaiman", Labels returns `terdakwa: "terdakwa"`. | 🔧 `existing_label_kept`. |
| `changed_pending_object_ids` | 🔧 repair | A pending ID got no label: trees use `barang_bukti`, Labels omits it. | 🔧 `label_from_id`: "barang bukti". |
| `unused_object_labels` | 📝 diagnostic | A label for an ID no tree uses (kept, harmless). | — |

### 9. Direct trees (a1)

**Saved stage:** `translation_tree` · **Used by:** a1 · **Code:** [`steps/direct_trees.py`](../spo_legal/checks/steps/direct_trees.py)

**Read top to bottom:** 1 🛑 `objects` and `sections` present · 2 `objects` as an `{id: label}` dictionary · 3 🛑 one section per prepared section, same IDs and order, each with trees · 4 each tree key (the model names its own units here) · 5 trees as Unpack · 6 🔧 IDs used without a label get one from the ID (`changed_pending_object_ids`, as Labels).

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `changed_section_count` | 🛑 stop | 3 sections returned for 4 prepared ones. | — |
| `changed_section_order_or_id` | 🛑 stop | Section 2 is `a1_u3` where `a1_u2` was prepared. | — |
| `expected_nonempty_tree_dictionary` | 🛑 stop | A section's `trees` is empty or not a dictionary. | — |
| `duplicate_unit_id` | 🔧 drop unit/entry | Two sections use the same tree key. | 🔧 the later one is dropped. |
| `unit_id_is_semantic_id` | 🔧 drop unit/entry | A tree key is also an object ID in `objects`. | 🔧 that unit is dropped. |
| `no_usable_units` | 🛑 stop | No tree key was usable. | — |

### 10. Assembly (code, after the last model call)

**Saved stage:** `translation_assembly` (a1: inside `translation_tree`) · **Used by:** a1, a2, a3, b1, c1, extra-a5 · **Code:** [`compilation.py`](../spo_legal/checks/compilation.py), [`final_sr/preservation.py`](../spo_legal/checks/final_sr/preservation.py), [`final_sr/unknown_markers.py`](../spo_legal/checks/final_sr/unknown_markers.py)

**Read top to bottom:** Code compiles the kept trees into SPO statements and AND/OR groups, declares `{"value": text}` literals as objects, checks its own work, and assembles the fixed sections. A unit that fails to compile is dropped on its own.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `empty_compiled_group` | 🔧 drop unit/entry | An AND/OR would compile to an empty group. | — |
| `empty_conjunction_branch` | 🔧 drop unit/entry | An AND/OR member is a node without edges, so it yields no statement to combine. | — |
| `cyclic_content_reference` | 🔧 drop unit/entry | A content `ref` cycle met while compiling (normally already dropped by Unpack). | — |
| `expected_id_number_value_or_null` | 🛑 stop | A compiled statement target is not an ID, number, literal or `null` (the tree check prevents it). | — |
| `nonfinite_number` | 🛑 stop | A numeric target is infinite or NaN. | — |
| `unpacking_content_not_preserved` | 📝 diagnostic | Compiler self-check: a tree edge or AND/OR is missing from the compiled SR (`tree_edge_not_encoded`, `tree_conjunction_not_encoded`). A failure is a bug in `translation/compile/`, not a model error. | — |
| `tree_edge_not_encoded` | 📝 diagnostic | Detail of the self-check: one tree edge with no statement. | — |
| `tree_conjunction_not_encoded` | 📝 diagnostic | Detail of the self-check: one AND/OR with no group. | — |
| `unknown_marker_unrepresented` | 📝 diagnostic | A unit's source text has `_unk_` but none of its statements or labels does. | — |

### 11. Final SR (acceptance, every workflow)

**Saved stage:** `translator` / `05_final` · **Used by:** all · **Code:** [`final_sr/repairs.py`](../spo_legal/checks/final_sr/repairs.py), [`final_sr/structure.py`](../spo_legal/checks/final_sr/structure.py), [`final_sr/sections.py`](../spo_legal/checks/final_sr/sections.py)

**Read top to bottom:** First the repairs code can do exactly, then **one verdict**: the graph contract plus the prepared sections. A failed verdict keeps the SR as `05_final/candidate.json` (`failed_final_sr`): never reconstructed or judged. For tree workflows the SR is built by our compiler, so a verdict failure there means a code bug; only a0 writes its SR itself.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `undeclared_reference` | 🔧 repair | A statement names something nothing declares. a0 wrote `"2 dua bagian"` where an ID belongs. | 🔧 another spelling of a declared ID is respelled (`reference_respelled`); a readable ID is declared with a label from the ID (`declared_as_object`); free text becomes a literal object `value_2_dua_bagian` (`declared_as_literal`). Strict mode: 🛑 candidate. |
| `changed_prepared_section_heading` | 🔧 repair | a0 rewrote a heading: prepared "Pasal 365 ayat (2) ... / Ad 2 unsur mengambil barang ...", SR "Pasal 365 ayat (2) ... / dakwaan tun...". | 🔧 `prepared_heading_restored` when the section ID and position still match. |
| `changed_prepared_section_id` | 🛑 stop | A section's ID differs from the prepared one. | — |
| `changed_section_count` | 🛑 stop | The SR has another number of sections. | — |
| `expected_object` | 🛑 stop | The SR (or a record in it) is not a JSON object. | — |
| `expected_exact_core_fields` | 🛑 stop | The SR lacks `objects`/`sections` or has other fields. | — |
| `unexpected_schema_version` | 🛑 stop | The SR declares another schema version. | — |
| `expected_nonempty_array` | 🛑 stop | `sections` (or a group's members) is empty. | — |
| `expected_exact_section_fields` | 🛑 stop | A section is not `{id, heading, statements, groups}`. | — |
| `expected_nonempty_id` | 🛑 stop | A section, statement or group has no ID. | — |
| `duplicate_section_id` | 🛑 stop | Two sections share an ID. | — |
| `expected_nonempty_heading` | 🛑 stop | A section heading is empty. | — |
| `expected_array` | 🛑 stop | `statements` or `groups` is not a list. | — |
| `duplicate_id` | 🛑 stop | One ID names two things, e.g. two groups both `g_1`. | — |
| `expected_nonempty_label` | 🛑 stop | An object label is empty. | — |
| `expected_exact_statement_fields` | 🛑 stop | A statement is not `{id, spo}`. | — |
| `expected_three_item_array` | 🛑 stop | `spo` is not `[subject, predicate, object]`. | — |
| `expected_id` | 🛑 stop | A subject is not an ID. | — |
| `expected_nonempty_relation` | 🛑 stop | A predicate is empty. | — |
| `expected_id_number_or_null` | 🛑 stop | An object position is not an ID, number or `null`. | — |
| `nonfinite_number` | 🛑 stop | An object position is an infinite number. | — |
| `expected_exact_group_fields` | 🛑 stop | A group is not `{id, operator, members}`. | — |
| `expected_AND_or_OR` | 🛑 stop | A group's operator is not `AND` or `OR`. | — |
| `expected_ids` | 🛑 stop | A group member is not an ID. | — |
| `duplicate_member` | 🛑 stop | A group lists the same member twice. | — |
| `expected_statement_or_group_reference` | 🛑 stop | A group member is an object, not a statement or group. | — |
| `cyclic_statement_or_group_reference` | 🛑 stop | Statements/groups refer to each other in a circle. | — |
| `invalid_representation` | 🛑 stop | A saved SR cannot be read (reconstruction input). | — |

### 12. Reconstruction (succeeded cases only)

**Saved stage:** `verbalizer` · **Used by:** all, when reconstruction is on · **Code:** [`reconstruction.py`](../spo_legal/checks/reconstruction.py)

**Read top to bottom:** 1 🛑 a valid block per element, in the SR's order (else no reconstruction and no judgment) · 2 📝 `_unk_` kept.

| Code | Kind | What it means (example) | What happens |
| --- | --- | --- | --- |
| `invalid_reconstruction_json` | 🛑 stop | The verbalizer response is not JSON. | — |
| `invalid_reconstruction_blocks` | 🛑 stop | The response is not `{"blocks": [...]}`. | — |
| `changed_reconstruction_element_ids_or_order` | 🛑 stop | Blocks name other elements, or another order, than the SR. | — |
| `unknown_marker_not_preserved` | 📝 diagnostic | An element's SR content has `_unk_` but its sentences do not; recorded in `run.json` as `reconstruction_diagnostics`, the judge still runs. | — |

## Other checks

Outside translation: the optional a0 reference correction, the judge's inputs and
responses, and the stream-guard settings. Each module's docstring explains it.

| Module | Codes |
| --- | --- |
| [`evaluation/jev_answers.py`](../spo_legal/checks/evaluation/jev_answers.py) | `choice_not_highest_probability`, `invalid_choice_answer`, `invalid_choice_confidence`, `invalid_choice_probabilities`, `missing_or_unexpected_question_answer` |
| [`evaluation/llm_judgment.py`](../spo_legal/checks/evaluation/llm_judgment.py) | `element_id`, `expected_array`, `invalid_assessment`, `invalid_document_judgment_fields`, `invalid_judgment_fields`, `invalid_judgment_json`, `invalid_unit_id`, `invalid_verdict`, `missing_duplicate_or_reordered_element_judgment`, `missing_duplicate_or_reordered_unit_assessment`, `missing_reason`, `reasons` |
| [`evaluation/pairs.py`](../spo_legal/checks/evaluation/pairs.py) | `element_pairs_required`, `evaluation_reconstruction_element_mismatch`, `evaluation_source_sr_element_mismatch`, `invalid_element_pair`, `invalid_heading_passage_ids`, `invalid_or_duplicate_element_id`, `invalid_or_duplicate_text_unit` |
| [`generation/stream.py`](../spo_legal/checks/generation/stream.py) | `invalid_stream_guard_policy` |
