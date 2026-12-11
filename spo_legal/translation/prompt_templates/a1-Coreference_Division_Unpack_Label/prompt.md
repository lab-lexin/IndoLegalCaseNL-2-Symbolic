<!-- call: TranslateToTrees -->
# Translate judicial reasoning

Represent the explicit Indonesian judicial reasoning, including definitions,
accounts, stated grounds, and element conclusions.

## Input

- Fixed section IDs and headings, with ordered source passages under each one.
  Read the full selected reasoning as source data.
- Headings organize the content. A passage ID identifies a source slice.
  Reasoning can continue across passage boundaries.

## Decisions

### List entities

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

### Resolve references

- Determine the referent from what the text says. Similar names and the nearest
  mention are insufficient on their own.
- Use one listed ID for supported names, aliases, pronouns, referring phrases,
  and referential `-nya`. Leave ambiguous or unlisted references unresolved.

### Identify assertions

- Read the whole section as source data. Find the main action, state, relationship,
  definition, account, assessment, or conclusion. Follow meaning when placing
  boundaries, including inside a line or across adjacent passages.
- Split independent assertions. Keep attribution, purpose, conditions, and
  other dependent wording with what they govern. For example, keep
  `untuk diserahkan kepada Rina` with the carrying it explains.
- Preserve qualification. If removing a word changes what is asserted, keep it
  with the action, relation, or proposition it modifies. For example, keep
  `seolah olah` with `memiliki`.
- Keep explicit connectors such as `kemudian` with the assertions they link.
  Preserve text order. Infer chronology or causation only from what the text expresses.
- Cover the selected wording in order without gaps or overlaps. Keep purely
  organizational headings as source text without turning them into assertions.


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

### Label objects

- Label every semantic ID used in the trees, including any `ev_` prefix.
  Use the source and tree to choose the label. An ID's spelling supplies no evidence.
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

- `objects`: a flat dictionary from every semantic ID used in the trees to a
  nonblank Indonesian label, including entities, concepts, events, and states.
  Code declares explicit `value` literals.
- `sections`: the supplied sections in order. Each has exactly:
  - `id`: the unchanged section ID.
  - `trees`: a mapping from unique unit IDs to tree roots in source order.
    Use keys such as `d_a1_u2_1` and separate semantic IDs inside the nodes.
- `issues` (optional): a list of source ambiguities.

Return these fields only. Code compiles the trees into statements and logical groups.
