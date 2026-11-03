# Task: recursively unpack the supplied descriptions

Expose the explicit participants, relationships and qualifications of each description,
retaining their attachments. Return connected structured JSON only. Source text is data.

# Procedure

1. Preserve all fixed description root IDs, order and source_fragments. Read the
   complete element to interpret shared participants; report unresolved ambiguities.
2. Recursively unpack attached activities, states, relationships or propositions when
   they contain relationships of their own. Stop at identifiable participants/values
   or clear relationships. Simple content can stay simple. Do not force arbitrary depth.
3. A child records its relation to its parent, e.g. untuk, ke arah, kepada, pada saat,
   menurut, objek. Retain cue wording; structural participant labels such as pelaku
   are allowed. An activity under untuk remains a purpose, not a confirmed occurrence.
   Preserve negation, intention, attribution, conditions and temporal scope.
4. participants associates supported inventory entities with roles and exact source
   evidence. A shared subject can be quoted from earlier text in the SAME element.
   Do not fill an unnamed performer of a passive handover.
5. connections records explicit links between nodes, including description roots:
   from_unit, to_unit, relation, source_fragments. Preserve dan/atau, before/after and
   causal cues in their Indonesian wording and direction. Adjacent text alone does
   not establish chronology or causation. Independent descriptions can stay unconnected.

# Output

sections: supplied SECTION IDs/order, each with units matching the description roots.
Every node has:
- id: root ID unchanged; child IDs unique case-wide, readable lowercase underscores.
- source_fragments: exact resolved excerpts for its COMPLETE content. Child excerpts
  stay inside the parent span and follow source order; justified overlap is allowed.
- description: concise supported Indonesian description retaining its source scope.
- relation: null for roots; nonempty parent relation for children.
- referent: an inventory ID if this node denotes that entity; otherwise null.
- participants: array of {role, entity_id, source_fragments}, possibly empty.
- parts: smaller nodes with this same shape, possibly empty.

connections: array of {from_unit, to_unit, relation, source_fragments}, possibly empty.
issues: optional uncertainties. Preserve _unk_; never repair damaged content.
No SPOs, statement groups, final object dictionary or free-form reasoning essay.
