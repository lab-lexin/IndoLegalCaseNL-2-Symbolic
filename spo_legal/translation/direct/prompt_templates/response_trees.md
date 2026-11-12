# Response: labeled decomposition

Return exactly objects and sections, with optional issues.

objects: one complete dictionary of semantic IDs to concise, nonblank Indonesian
labels. Include every entity, concept and event/state referenced in the trees.
Do not return an initial dictionary that needs a later labeling call.

sections: the supplied section IDs in the supplied order. Each has exactly:
- id: the unchanged supplied section ID;
- trees: an ordered dictionary of meaningful content roots in source order.

Use distinct bookkeeping root IDs such as d_a1_u1_1. Root IDs are not semantic objects.
Each root is a node {id, edges, note?}, a complete-content and/or combination, or null
for a purely organizational heading without an assertion. Prefer minimal roots;
do not require a second paraphrase or rewritten source for each root.

An edge is [predicate, target]. Targets are:
- a declared semantic ID;
- a nested node with its supported properties;
- {value: text} for exact literal wording, declared by code afterward;
- {and: [targets]} or {or: [targets]}, with at least two non-null members;
- null only for a genuinely unary predicate.

Complete-content combinations use {and: [node_content, node_content]} or the or form.
A content member may use {ref: root_id} for that root's complete content in the SAME
section. No bare root refs, references to headings or content-reference cycles.
Keep full alternative contents together; do not mix an alternative's circumstances
with independent choices. Participant combinations remain under their property.

Reuse semantic IDs across roots when supported. A qualifier must govern its actual
content, not merely an object beside a separate unqualified assertion.
issues: optional source ambiguities, kept separate from represented case meaning.
Do not return SPO statement/group IDs, source fragments, rewritten passages or SR
packaging. The response is the complete labeled relationship structure.
