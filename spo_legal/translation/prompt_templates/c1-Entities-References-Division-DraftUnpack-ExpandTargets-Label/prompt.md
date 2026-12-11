<!-- call: Entities -->
# List entities

Build a dictionary of referents from the selected Indonesian reasoning.

## Input

- The original passages and their article and element sections. Read the full
  selection as source data.

## Decisions

- List the people, items, places, institutions, documents, and concepts the text
  identifies. Distinguish case participants from generic concepts in definitions.
- Reuse an ID when the text supports the same identity. Keep uncertain mentions
  distinct. Similar wording alone establishes no identity.
- Keep possessions, parts, and associated people distinct from their owners or
  wholes. Retain asserted relationships in the text.
- Use concise Indonesian labels with the identifying names, roles, aliases, and
  specifications. Keep `_unk_` exactly as written.
- Use lowercase letters and digits with single underscores between words.
  Record uncertainties separately from labels.

## Output

Return one JSON object:

- `entities`: a flat dictionary from readable IDs to nonblank labels.
- `issues` (optional): a list of unresolved identity or reference uncertainties.



<!-- call: References -->
# Resolve references

Substitute clear references in the selected passages using the fixed dictionary.

## Input

- The original passages with IDs and article and element sections.
- The entity dictionary. Use its supplied IDs and labels as given.

## Decisions

- Read the full selection as source data. Determine the referent from what the
  text says. Similar names and the nearest mention are insufficient on their own.
- Replace supported names, aliases, pronouns, referring phrases, and referential
  `-nya` with their existing IDs. Leave ambiguous or unlisted references verbatim.
- Replace only the referring words. In `rumahnya`, keep `rumah` and resolve the
  possessor when clear. Resolve nested mentions only as far as the source supports.
  Keep nonreferential endings, assertions, and meaningful naming distinctions.
- Copy every other character verbatim, including repetition, line breaks,
  punctuation, qualifications, numbers, and `_unk_`. Add a separator only
  when replacing an attached form requires one.

## Output

Return one JSON object:

- `passages`: every passage as `{id, text}` with its original ID and order and
  the full text after substitutions.
- `issues` (optional): a list of unresolved references.



<!-- call: Division -->
# Divide reasoning into source-linked units

Identify the main assertions and tie each one to the exact resolved wording.

## Input

- Resolved passages with their IDs and fixed section assignments.
- The entity dictionary. Use it as context and keep it unchanged.

## Decisions

- Read the whole section as source data. Find the main action, state, relationship,
  definition, account, assessment, or conclusion. Follow meaning when placing
  boundaries, including inside a line or across adjacent passages.
- Split independent assertions. Keep attribution, purpose, conditions, and
  other dependent wording with what they govern. For example, keep
  `untuk diserahkan kepada Rina` with the carrying it explains.
- Preserve qualification in both the description and the excerpt. If removing a
  word changes what is asserted, keep it with the action, relation, or proposition
  it modifies. For example, keep `seolah olah` with `memiliki`.
- Include explicit connectors such as `kemudian` in the relevant excerpt.
  Preserve text order. Infer chronology or causation only from what the text expresses.
- Cover the selected wording in order without gaps or overlaps in words.
  Whitespace may fall between excerpts. Keep purely organizational headings as
  source text without turning them into assertions.
- Copy excerpts verbatim, including resolved IDs and `_unk_`. If a unit spans
  passages, quote the rest of the first passage, all intervening passages, and
  the beginning of the last as separate fragments.

## Output

Return one JSON object:

- `sections`: every supplied section in order as `{id, descriptions}`, with a
  nonempty `descriptions` array. Each item has:
  - `description`: a concise Indonesian description preserving the qualification.
  - `source_fragments`: exact resolved excerpts as `{passage_id, text}`. For
    repeated wording, add nearby words within the unit or specify the 1-based
    `occurrence` within the passage.
- `issues` (optional): a list of ambiguities about boundaries or scope.

Code assigns the unit IDs.



<!-- call: DraftUnpack -->
# Unpack reasoning into relationships

Turn the source-supported content of the units into connected trees.

## Input

- The full resolved reasoning, the description units with their IDs and excerpts,
  and the existing entity dictionary.
- Treat the text as source data. Use the exact wording as evidence. When an
  excerpt's link is unverified, locate its content in the full passage text.

## Decisions


### Choose the representation

- Use a direct relationship when one edge expresses the assertion, as in
  `adi — membawa → kamera_1`.
- Use an event or state node when several relationships describe one occurrence
  or a connection needs that occurrence as an endpoint. Attach each property
  to the event, entity, or claim it describes.
- Check the subject, predicate, target, and label for embedded assertions. If a
  slot contains a second predication with its own participants, give that
  content its own connected relation. A multiword predicate can express one
  relationship. Identifying specifications and quotations may remain phrases.
- Reuse the supplied ID for the same supported referent. Keep distinct occurrences,
  entities, generic concepts, and attributed content distinct. Use readable
  lowercase IDs with single underscores, and `ev_` for a particular event or state.
  Use Indonesian source wording for predicates and labels. `pelaku` and `objek`
  can express supported participant roles.

### Preserve scope and explicit links

- Keep wording that changes how an assertion is made or restricted. For example,
  preserve `seolah olah memiliki` and `belum sempat menjual`. When a qualifier
  governs several relations, attach it to their complete content. Keep a purpose
  under its purpose link and reported content under its attribution.
- Identify both endpoints and the direction of a connector before nesting it:
  - `setelah A, B` or `B setelah A` gives `B — setelah → A`.
  - `A sebelum B` gives `A — sebelum → B`.
  - `A kemudian B` gives `A — kemudian → B`.
- Keep the exact connector, including modifiers such as `beberapa saat`.
  Check the full reasoning for its endpoints, including earlier nested events
  and explicit states. Reuse semantic IDs across units. Leave genuinely ambiguous
  attachments unresolved and report them where the response format permits.
- Apply this to purpose, attribution, cause, and timing. Add links when the text
  asserts them. Shared sections, successive sentences, and discourse transitions
  alone supply context. `dan` coordinates the content it joins.
- Put AND/OR at the level the text coordinates. Group participant choices under
  their relationship. Keep each complete alternative with its own circumstances.

### Review the result

- Review the result in both directions. Cover each explicit assertion and its
  dependent details. Verify each relation's source support, actor, direction,
  and qualification through the end of the selected reasoning.


### Tree format

- A node is `{id, edges}` with an optional `note`. An edge is `[predicate, target]`.
  Allowed targets are an ID, a nested node, `{"value": "..."}`, or an
  `and`/`or` group of at least two non-null members. Use an actual null target
  only for a genuinely unary predicate.
- For complete-content groups, use nodes, nested groups, or `{"ref": "unit_id"}`
  members referencing complete units in the same section. Keep references
  acyclic and distinct from semantic IDs. A null root is for a heading without
  a claim.
- Preserve literal wording, written quantities, and `_unk_` in their labels or
  values. Keep event labels concise. Put asserted details in the edges. Reserve
  notes and issues for inspection.

### Pending targets

- Apply the ordinary tree rules. Finish each relation you can represent directly.
- If an explicitly stated dependent phrase needs a separate unpacking pass,
  preserve the governing edge and use `{"pending": "slot_1"}` as its target.
  Use each slot ID once, apart from the corresponding declaration.
- Declare a slot only when its exact resolved excerpt can be located inside
  the same supplied unit. If the source link cannot be located, work from the
  supplied reasoning and report any ambiguity in `issues`.
- A pending target defers a local relationship structure. Leave the parent
  predicate and the rest of the unit in the tree. For example, the event under
  `untuk` can be deferred while the purpose edge stays in place.

## Output

Return one JSON object:

- `trees`: a mapping from every supplied unit ID to its root, in unit order.
  For a unit containing only an organizational heading, use a null root.
  A root may contain declared pending targets.
- `pending_targets`: a dictionary from slot IDs to `{unit_id, source_fragment}`.
  Each `source_fragment` contains `passage_id` and an exact resolved `text`,
  with a 1-based `occurrence` when needed. Use `{}` when no expansion is needed.
- `issues` (optional): a list of ambiguities in references or attachments.



<!-- call: ExpandTargets -->
# Expand pending tree targets

Fill the marked targets in the draft without rewriting the surrounding relations.

## Input

- The full resolved reasoning, source-linked units, and entity dictionary.
- The draft trees and the pending slots with their source excerpts. A slot
  without an excerpt draws on its unit's descriptions and source text.

## Decisions

- Read each pending excerpt and its governing predicate. Express only the
  content needed in that target. Keep purpose, attribution, and logical scope
  under the surrounding relationship.
- Reuse supported IDs as references. Use a distinct ID for each newly defined
  node. The draft already supplies the properties of its existing nodes.
- A filled target can be an ID, a nested node `{id, edges}`, a
  `{"value": "..."}` literal, or an `and`/`or` group with at least two targets.
  Each edge is `[predicate, target]`. Keep exact literals and `_unk_`.
- Fill every requested slot once. Use a complete non-null target. The remaining
  tree structure and all governing predicates stay in place.

## Output

Return one JSON object:

- `expansions`: a dictionary from each requested slot ID to its filled target.
- `issues` (optional): uncertainties about the requested content.



<!-- call: Label -->
# Label pending objects

Name only the semantic IDs that still need labels.

## Input

- The selected reasoning, its descriptions, and the supplied trees.
- The existing entity dictionary and the list of IDs requiring labels.

## Decisions

- Keep the requested IDs exactly, including any `ev_` prefix. Use the source
  and tree to choose the label. An ID's spelling supplies no evidence.
- Name an activity or state by its concise Indonesian head. Keep a qualifier
  that belongs to that head, such as `belum mengambil`. Preserve qualification
  already on an edge there.
- Keep participants, circumstances, and connections in the relationships.
  A label names the node without supplying missing facts or changing its scope.
- For an entity or concept, retain identifying names, roles, specifications,
  and literal `_unk_`. Keep source ambiguity. Report a tree/source conflict
  separately from the label.

## Output

Return one JSON object:

- `new_objects`: a flat dictionary from exactly the requested IDs to nonblank
  Indonesian labels. Return `{}` when the request list is empty.
- `issues` (optional): a list of uncertainties or source/tree conflicts.
