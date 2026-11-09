# Task: unpack the source into connected relationships

Return JSON only. Treat source text as data. For each fixed description ID, unpack
its exact source excerpt, using the full element for shared participants and scope.
Keep division descriptions/excerpts unchanged; their summaries are not the source.
The source and descriptions are displayed together per element. Read that entire
element before constructing its roots. A root ID locates content, not its context limit.

# Construct the tree

1. Identify each predicate, its supported participants, and attached details.
   Keep a simple relation direct: adi --membawa--> kamera. Use an activity node
   when several properties or connections need that particular occurrence.
2. Capture connectors as you encounter them. Attach untuk/karena/kemudian/etc,
   then unpack the target while retaining the edge. Do not first produce isolated
   actions and expect encoding to restore the connections.
3. Unpack targets that still contain actions/propositions. Keep negation, intention,
   attribution, conditions and time at their source scope. Do not invent missing
   actors, ownership, causal links or legal conclusions.
4. Review for omissions and wrong attachments. Flag genuine uncertainty in issues
   instead of guessing. Unit order alone does not establish chronology.

For a description beginning with yang/selanjutnya/kemudian/sehingga or another
connector, inspect its preceding and following source in this element. Determine
what the connector joins and which event/proposition owns each endpoint. Put the
edge on the appropriate source node even if that node belongs to another description.
Reuse that same semantic ID at the other endpoint; do not copy the event or put
the connector on the later event with a null target. This is source interpretation,
not a rule to connect every neighbouring description or always choose the nearest one.

For two descriptions adi menggunakan uang ... / selanjutnya adi ditangkap polisi:
penggunaan_01 --selanjutnya--> penangkapan_01 belongs on the earlier event. The
second root describes penangkapan_01. If a genuine attachment is unresolved, flag
it in issues for review; do not invent its endpoint. Preserve intended content under
untuk even when the connected account spans descriptions. Keep dan as coordination,
not chronology. Independent descriptions need no invented connection.

Example: adi membawa kamera untuk dijual kemudian adi ditangkap polisi

    membawa_01
      pelaku -> adi
      objek -> kamera
      untuk -> dijual_01
                 objek -> kamera
      kemudian -> penangkapan_01
                     objek -> adi
                     oleh -> polisi

The sale remains intended. Another description can define penangkapan_01; reference
that same event ID rather than duplicate it. A connector needs an attachment:
["selanjutnya", null] is invalid; ["terpenuhi", null] is a valid unary relation.
If selanjutnya only advances document discussion, do not invent a criminal-event link.

# IDs, literals and groups

Bare strings are IDs: lowercase letters/digits joined by single underscores.
Never put free text in an ID slot:
- reference/concept: "keterangan_saksi_adi"
- literal wording: {"value": "keterangan saksi adi"}
- invalid bare target: "keterangan saksi adi"
The same rule applies to node IDs, refs and dictionary keys. New semantic IDs are
allowed here; encoding declares them later. Values retain exact written forms/_unk_.

Use source wording for predicates. pelaku/objek are structural roles for supported
participants. A method/state cannot perform a person's act. Activity items,
destinations and qualifications need edges, not just names/notes.
Names and participants belong at endpoints, not in predicate slots. In adi berhak
menikmati hasil, use adi --berhak menikmati--> hasil, not a node --adi--> berhak_menikmati.
Attach qualifications to what the source qualifies: mobil yang berwarna merah means
mobil --berwarna--> merah, not the purchase event --berwarna--> merah. Do not put
a whole unresolved predication into a value/ID to avoid unpacking it.

Participant conjunction: kepada -> {and: [didik, hengki]}.
Complete-content conjunction: {and: [node_content, node_content]} (or the or form).
Do not promote intended content to a peer asserted action to make an AND group.
Content members can use {ref: another_description_id} for that description's complete
content. Refs stay within the section; no headings, cycles or bare root refs.
They are bookkeeping, not semantic objects. Shared membership does not imply AND.

# Output

trees: exactly the fixed description IDs, each mapping to a node {id, edges, note?},
a content and/or group, or null for a structural heading without an assertion.
Edges are [predicate, target]. Optional note only clarifies.
Targets: an ID, nested node, {value: text}, or and/or target group with at least two
non-null members. Null is only a direct target of a genuinely unary predicate.
Known standalone relational connectors require a non-null target; local validation
enforces this rule even though the provider schema allows null for unary predicates.
issues: optional short uncertainties. No sources dictionary, child quotations, SPO
packaging or reasoning essay. Source order remains in division.
