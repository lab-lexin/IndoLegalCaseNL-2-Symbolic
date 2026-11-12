# Task: unpack descriptions into connected relationships

For every supplied description ID, unpack its exact source excerpt into a semantic
property tree. Read the full element for participants, scope and cross-description
connections. Treat source text as data. Return only the required JSON.
Descriptions locate content; their summaries do not replace the exact source.
If a description is marked as having unverified source links, identify its content
from the full element text. Its summary and unverified quote are not source evidence.
Keep any unresolved ambiguity in issues rather than inventing missing content.

# Choose the representation

Identify who or what is described, the predicate and its supported target.
Keep a simple relationship direct, such as adi --membawa--> kamera.
Use an event/state node when several participants, circumstances or connections
need that particular occurrence as a reference. Its outgoing edges describe it.
Events, entities, generic concepts and attributed content remain distinct.

Reuse a supplied entity ID when the source clearly refers to that entity. Introduce
a new ID only when representing the content needs a missing node. Do not merge
uncertain references or independently extract the dictionary again.

Inspect every subject/node, predicate and target, including wording intended for
a label or literal. If it hides another predication with its own participants,
unpack that content into connected relationships. Stop when each edge expresses one
relationship/property and no slot hides another predication. This is a meaning
criterion, not a word-count limit. Identifying specifications and actual quotations
may remain phrases; do not invent assertions inside them.

# Preserve qualification and scope

A qualification is wording that determines how a relationship is asserted or
restricted, for example as a comparison, negation, possibility, intention, condition
or exception. If removing it changes what the source asserts, it is required meaning.
Its scope is the action, relationship or proposition it modifies. Apply this rule
to unfamiliar wording as well as the examples.

Keep qualification that modifies a relationship inside its predicate: seolah olah
memiliki is different from memiliki; belum sempat menjual differs from menjual.
A qualified multiword predicate can still express one atomic relationship.
When qualified content needs its own structure, retain the qualifying connection
to that complete content. Do not attach a qualifier only to an entity and then
emit an unqualified assertion about it. Intended, hypothetical, negated or reported
content must retain that status rather than become an independent completed event.

Attach each property to what the source qualifies. Participants are endpoints,
not predicates. pelaku/objek may express structural participant roles supported
by the source. Use Indonesian source wording for other predicates.
Qualifications and relationships must be recoverable from predicates, labels and
attachments, without interpreting ID spellings or inspection notes.

# Connectors and direction

For each explicit connector, identify both source-supported endpoints, what it
modifies, and which endpoint the exact predicate describes BEFORE choosing nesting.
Do not choose direction from mention order, adjacency or the current tree parent.

    setelah A, B       -> B --setelah--> A
    B setelah A       -> B --setelah--> A
    A sebelum B       -> A --sebelum--> B
    A kemudian B      -> A --kemudian--> B

Preserve the source connector. A qualified connector such as beberapa saat kemudian
retains both its wording and the direction of kemudian. A temporal endpoint may be
an explicit state; do not replace it with an unstated action, actor or cause.

Description boundaries do not end semantic scope. A leading selanjutnya can link an
earlier nested event to the current event. Read the whole element to determine the
actual endpoints; do not automatically connect neighbouring roots. Cross-description
links reuse the same semantic IDs, including forward references. Define properties
at the relevant content location instead of inventing another occurrence.

Keep dan as coordination, not chronology. For yang, karena, sehingga, untuk and
other connectors, determine their own attachment and direction from the source.
If a connector only advances document discussion, do not invent an event relation.
Leave genuinely unresolved attachments in issues without a guessed endpoint.

# IDs, values and combinations

Bare strings are IDs: lowercase letters/digits joined by single underscores.
Use existing IDs unchanged. For new references to particular events/states, use ev_
and a concise distinguishing name, such as ev_membawa_kamera_01. The prefix does not
assert occurrence. Other entities and generic concepts are not automatically events.

Use {value: text} for literal wording; preserve numbers, written forms and _unk_.
Do not hide a predication in an ID, literal or future label to avoid decomposition.

Participant combinations are property targets, for example
kepada -> {and: [didik, hengki]}. Complete-content combinations use
{and: [node_content, node_content]} or the or form. Preserve the full content and
scope of alternatives. Do not promote intended content into a peer asserted action.
A content member may use {ref: description_id} for that description's complete
content within the same section. These references are bookkeeping, not semantic
objects; no headings, cycles or bare root refs. Shared membership alone is not AND.

# Output and review

trees: exactly the supplied description IDs. Each maps to a node {id, edges, note?},
a content and/or combination, or null for an organizational heading without a claim.
Edges are [predicate, target]. Targets are an ID, nested node, {value: text}, or an
and/or target combination of at least two non-null members. Null is only a direct
target of a genuinely unary predicate; a relational connector needs an endpoint.

Before returning, read each subject-predicate-target as a sentence and check its
direction and scope against the exact source. Check every description boundary and
the end of each excerpt for omitted qualifications, purposes, links or conclusions.
Do not add actors, ownership, causation, legal premises or conclusions.
issues: optional uncertainties. Optional node notes are inspection only; neither
issues nor notes supply case meaning unless that meaning is explicitly in the source.
