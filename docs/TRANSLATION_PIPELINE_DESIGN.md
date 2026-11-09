# Translation pipeline design: prepared packet to final SR

Status: design realigned on 5 November 2026 for staged v0.18. The model inventories
entities, resolves references, divides descriptions, unpacks connected relationships,
then completes pending labels. Code compiles the accepted property tree into SPOs
and AND/OR groups. No second model interpretation of that tree is requested.

The element is the meaning context; units organize source/output locations. Keep
manageable dependent continuations together, and retain explicit cross-unit edges
when a connected account spans units. Source and units are displayed together per
element. Neither adjacency nor shared membership implies a new connection.
Code preserves the selected relationships; semantic errors in unpacking still need
review. This increment has source inspection only, with no tests or model calls.

The previous design was realigned on 3 November 2026. Staged v0.13 separated entity inventory,
reference resolution, description division, recursive unpacking and SPO encoding into
five calls, followed by code assembly. See the
[current I/O contracts](TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline).
Selected reasoning includes unsur 1; external packet context is excluded. Ambiguous
references stay literal. The richer mention/identity-cluster design remains a future
option. Unit IDs organize inspection; semantic entity/activity IDs connect SPOs.
Each edge can be atomic; an entire root-to-leaf path need not be one SPO.
This increment has source review only, without tests or model execution.

The preceding design was realigned on 2 November 2026. Its agreed hierarchy is one
ordered tree rooted at each prepared element discussion; see
[Element-rooted decomposition](#element-rooted-decomposition). Staged v0.12 realizes
two model calls: exact entity-reference substitution, then nested decomposition already
containing explicit SPOs/groups. Code collects these records without reinterpreting
them or generating links from tree edges. Readable identifiers and distinguishing
Indonesian descriptions are retained. See the
[implementation contract](TRANSLATION_PIPELINE_REALIZATION.md#current-implementation-nested-spo-decomposition-v09).
Packet preparation and final SR v0.2 remain unchanged.

The current intermediate unit has id, exact source_fragments, statements, groups and
recursive parts. Simple relationships stay direct; several properties can share an
entity; a particular activity/state gets an anchor where its details or connections
need one. Parent spans include their subdescriptions, with ancestor overlap allowed.
All source qualifiers, attribution, conditions and cross-unit connections are explicit
SPO records. Statement groups represent content, not ordinary paragraph objects.
This increment has source review only; no tests, compilation or model calls.

The earlier implementation notes retain their original versions and run evidence.
Translator v0.10 retains shared
referent resolution/minimal mention substitution before connected decomposition and
graph construction inside one direct call. It returns only the existing v0.2 SR.
V0.10 adds direct-SPO priority, an entity-label/relationship boundary and role/group
construction guidance. The [v0.10 run](../runs/development/20261026-direct-v010-five-case/review.md)
accepted four SRs structurally and rejected one correction-created cycle; source
inspection found serious remaining errors and repair damage. No tests or reconstruction.
The preceding [v0.9 five-case run](../runs/development/20261026-direct-v09-five-case/review.md) accepted
four SRs structurally and rejected one initial cycle; source review found substantial
meaning errors. No automated tests or independent semantic judge were run. The preceding
v0.8 seven-case run completed
structurally, while source review found meaning errors and damaging repairs.
Semantic-review and general repair policies below remain design work.

[TRANSLATION_PIPELINE_REALIZATION.md](TRANSLATION_PIPELINE_REALIZATION.md) connects
this design to the working referent-substitution, decomposition-tree and SPO outputs,
plus direct/staged system selection and independent model execution. The direct system
and injected model-runtime boundary are implemented. Staged v0.1 introduced three
initial calls, code-applied referent substitutions, saved decomposition and graph
mappings, and deterministic v0.2 assembly. The first authorized three-case run rejected
all reference outputs; downstream stages were not exercised in that run. No fixes,
reruns or tests were performed during that run.
See [the run review](../runs/development/20261027-staged-v01-hard-three/review.md) and the linked realization guide
for contracts, simplified passage input, correction-off default and batch stopping.

## Objective and boundary

Translate the explicit content and stated connections of selected Indonesian judicial
reasoning into a faithful, connected subject-predicate-object (SPO) representation.
Preserve the court's discussion, including its stated conclusions, without supplying
missing premises or independently deciding whether an element is legally fulfilled.

The boundary here is **prepared packet JSON -> final representation JSON**. Discovery
and cleaning of the full judicial document happen upstream. Source-free reconstruction
and experimental evaluation are separate downstream activities.

```text
Prepared packet JSON
        |
        v
Read prepared article/element boundaries and ordered source segments
        |
        v
Establish shared referents / minimally substitute mentions
        |
        v
Decompose each element into an ordered tree of meanings and their connections
        |
        v
Construct SPOs using shared referents
        |
        v
Assemble the complete representation
        |
        v
Check structure and record issues; apply only the configured correction policy
        |
        v
Final representation JSON + separately recorded check status
```

These are conceptual responsibilities, not a requirement for separate API calls,
intermediate files, or additional SR fields. Decomposition and SPO construction may
interact when interpreting a passage reveals a new event or claim referent.

## Input and unit of work

A prepared packet contains selected passages in source order, passage IDs and source
locations, case/source information, and separately marked context when supplied.
Selected passages define the translation target. Context helps interpret references;
it is not an additional passage to summarize. Preserve the supplied source text.

The primary working unit is a complete **unsur discussion**, called a chunk here.
Follow the judgment's actual divisions, including discussions combining several
elements. Each chunk supplies one organizational tree root. People and items can
retain supported identities across chunks. Event nodes primarily organize local
descriptions; broader event reconciliation is not a required translation step.

A line or packet passage is a source location, not necessarily a meaning boundary.
A source line can contain two element sections, and one section can span many source
segments. Prepared packets already distinguish their membership, including same-line
slices where necessary; translation does not rediscover those boundaries.

## Element-rooted decomposition

### One root, with children in source order

The complete reasoning for one element forms **one ordered tree rooted at that
element**. The root organizes all material selected for that discussion, including
definitions, accounts, findings and the court's stated element conclusion. Keep an
actual combined-element discussion under its prepared combined root.

The root's children follow the source's presentation order. Decompose a child further
where its wording contains related smaller meanings. A source segment is an anchor,
not a mandatory child: meanings can cross segments, and one segment can contain
several meanings.

```text
Element discussion (organizational root)
|-- 1. Definition appearing first
|   `-- Smaller meanings within the definition, where needed
|-- 2. Description appearing next, possibly spanning several source segments
|   |-- Action and participants
|   |-- Ownership attached to the item
|   `-- Purpose attached to the action
|-- 3. Another account or finding appearing later
`-- 4. The court's stated conclusion
```

This is an illustration, not a fixed four-part template or an actual case annotation.
The conclusion stays wherever it occurs in the source, including before later
discussion. Sibling order is textual, not temporal chronology. Preserve source
anchors so nesting does not erase where each detail originally appeared.

Distinguish **organizational containment/order** from **semantic connection**:

- Every child belongs to this element discussion and has a source position.
- Ownership, purpose, condition, timing, attribution, grounds and other semantic
  relationships require support in the wording.

Neighboring children need not have a direct semantic connection. Do not infer a
support edge from every child to the conclusion. The root is not an AND/OR group,
a legal premise, or an assertion that the element is fulfilled. Keep the stated
conclusion as translated content in its source position.

Cross-references can connect supported identities and explicit relationships across
branches. Do not force those relationships into artificial parent-child chains.
One organizational tree can therefore yield an SPO graph with separate semantic
components.

### Meaning units and the stopping rule

Use **meaning unit** as the general term. A unit can express a proposition, an
attached qualification, or connecting wording. It need not be an independently
asserted fact: `ke kios` needs the action it describes, and `milik Rina` needs the item.

Stop when each relationship has a clear destination in the representation and its
participants, attachments and scope are preserved. Use a direct SPO when sufficient,
several connected SPOs for a locally described event, and statement references for
claims being attributed or assessed. AND/OR represents the source's actual joint or
alternative meaning, not shared membership in the tree.

### Referents and local events

The first stage resolves entity identity; it does not finalize graph objects. Its
registry identifies people, items, places, documents and explicitly named concepts.
Full mention substitution uses one ID for the entire marked span, including multiple
words, while a dictionary retains its label. Resolve embedded entity references
first: rumahnya retains rumah and substitutes only nya with the supported person ID.
Choose the inner expression rather than simultaneously replacing its containing
phrase. The minimal rewrite retains its lexical head and necessary suffix spacing.
Event/claim expressions remain literal for decomposition, which interprets their
supported content and links to the relevant event or statement/group. Stage one
does not create event/claim aliases or antecedent-binding records.
The current v0.12 contract returns full minimally rewritten passages, not generated
coordinates. Code checks structure, line breaks and unknown markers and derives a
source/output diff for inspection. It neither places edits by matching generated
quotes nor certifies that every change is a valid reference substitution. The preceding
coordinate and flat-tag contracts remain in historical artifacts.
These are project implementation choices; standard mention-chain annotation does
not itself require rewriting the text.

Resolve supported pronouns, repeated mentions and referential suffixes while retaining
surrounding wording. Reusing an ID records an identity decision. Reconciling duplicate
extracted entity IDs afterward is also possible, but this optional mechanism remains
unspecified and unimplemented. Similar descriptions alone do not justify a merge.

Event nodes organize local action descriptions and their participants/circumstances.
Share a node across the details of that description and supported local references.
Global event deduplication is not required; matching actors or action labels do not
establish the same occurrence. Local event scope is semantic: the final JSON still
uses a shared dictionary and globally unique IDs.

Events can connect through ordinary SPOs, such as a taking linked to an intended
purchase by a purpose relation. No new recursive event type is required. Preserve
intended, denied and conditional scope; an event node alone does not assert completion.

### Literature-informed choices and evaluation

CoDe-KG informs recognition of sentence structure before splitting; Graphene informs
retention of contextual connections through splitting and extraction. These ideas
are complementary and do not dictate our intermediate JSON.

Structural recognition can initially be part of decomposition. A later comparison
may add explicit classification while keeping the intermediate target, final SR
and evaluation criteria fixed. A separate classifier, additional call, entity-merge
stage and predicate-canonicalization stage are not required by this design. Preserve
source-sensitive predicates and encourage reuse only for equivalent meaning/direction.

For this project, a decomposition unit has one central **predication** (relation and
arguments), its attached qualifications, or an explicit container/structural role.
Actions, states, properties, ownership and definitions all qualify. Embedded content
can be a predication's argument. One predication can require several binary SPOs;
neither word count, punctuation nor a fixed tuple count determines its boundary.
This is an operational adaptation, not a claim to implement a complete linguistic
annotation standard. Keep simple SPOs direct, use events only when needed, and retain
explicit scope/connections without supplying missing reasoning.

The staged realization fixes ID namespaces and presentation order in code to reduce
avoidable target variation for later SFT. This does not prove better training results,
establish one unique correct graph, or justify merging differently qualified predicates.
See the [v0.8 handoffs](TRANSLATION_PIPELINE_REALIZATION.md#current-implementation-explicit-reference-and-predication-handoffs-v08).

Source-free verbalization compared with the original is the primary planned fidelity
assessment. It provides evidence, not proof: a verbalizer may omit correctly encoded
meaning or supply a plausible missing connection. Supplement it with structural
checks and targeted source/SR inspection. Successful reconstruction does not justify
hiding entire assertions inside object labels.

The current contribution centers on the translation framework. Better translation
and data resources, and downstream uses, are possible extensions; credible fidelity
evaluation is still required within the current experimental scope.

## The conceptual procedure

| Responsibility | Work | Result |
| --- | --- | --- |
| 1. Understand the packet and establish referents | Read actual element boundaries, headings, order and context. Resolve supported mentions into shared objects before decomposition, using minimal substitution without paraphrasing verbs or connectors. | Source divisions and a shared referent dictionary, extended when later decomposition reveals more referents. |
| 2. Decompose each chunk | Place the complete discussion under one element root; preserve source order, smaller meanings, attachments and explicit connections. | One ordered element tree with meaning units and supported cross-references. |
| 3. Construct connected SPOs | Choose direct relations, event objects, or claim references. Reuse supported identities and equivalent predicates. Encode explicit combinations or alternatives. | Connected SPO statements and any required AND/OR groups. |
| 4. Assemble the case representation | Organize statements and groups into the source's element sections, using shared objects across the case. | One candidate representation in the agreed v0.2 format. |
| 5. Check and handle problems | Check structure, retain issues, and assess fidelity under the experiment's review procedure. Apply only an explicitly configured repair policy. | Final SR and separate information about completed checks and unresolved issues. |

### Separate a relationship and retain its attachment

Read the complete chunk before decomposing its parts. Identify the element and its
stated conclusion, if present; then examine actions, states, definitions, findings,
accounts, evidence, assessments, and other expressed content. These are reading aids,
not an exhaustive classification system or mandatory output labels.

For each smaller part, ask: **what relationship is expressed, what does it describe,
and how does it connect to the surrounding meaning?**

- A qualification specifies or limits meaning: time, location, immediacy, negation,
  intention, necessity, or an evidential assessment. Attach it to the right thing.
- An embedded claim is a statement presented inside an account or assessment, such
  as `majelis berpendapat bahwa [unsur ini terpenuhi]`. Preserve both the inner claim
  and whose assessment it is.
- Stated grounds are the basis explicitly given for a claim. Preserve the relevant
  source claims and their connection; do not invent a rule to complete the reasoning.

Do not split mechanically at every comma or conjunction. Several clauses may express
one qualified meaning; a single clause may contain several relationships. A name pair
such as `Didik dan Hengki` does not by itself describe two different events.

Stop splitting when an SPO can express a clear relationship and the remaining
qualifications and connections have a clear place. Smaller pieces need not be
independently asserted facts: they may belong to a purpose, denial, conditional, or
someone's reported account. Predicate phrases may retain qualifications when their
scope is clear.

### Choose the correct referent

| Modeling choice | When to use it | Example |
| --- | --- | --- |
| Direct relationship or state | The meaning can be expressed clearly between existing referents, or as a unary predicate. | An item's ownership; an element's stated fulfilment. |
| Event object | Participants, circumstances, or later references need a common reference to one particular action. | A sale connected to its sellers, item, buyer, and price. |
| Statement or group reference | The text describes a claim itself or an explicitly combined set of claims. | Attribution, proof assessment, stated grounds, or a connection between claims. |

An object is a referent, not only a physical thing or grammatical object. An event ID
identifies an action mentioned in the source; declaring it does not assert that the
action occurred. Preserve intended, denied, conditional, and attributed actions as such.

Event circumstances attach to the event; an item's properties attach to the item;
attribution and assessment of a claim attach to that claim. Do not use a statement ID
as a way to append the next words of an action description.

Reuse entity IDs when identity is supported, and local event references where supported.
Broader event reconciliation is deferred. Repeated participants or matching labels alone
do not establish the same event. Reuse a predicate for equivalent meaning and direction,
without merging different qualifications. Preserve unresolved ambiguity or conflicting
source descriptions rather than silently selecting an interpretation.

### Connect the pieces

Connections have three main forms:

1. **Shared identity:** statements reuse supported entity/claim IDs or a local event
   ID where its description/reference supports that identity.
2. **Explicit combinations or alternatives:** AND/OR groups combine statements or
   groups at the source's intended scope.
3. **Other stated relationships:** SPOs express purpose, timing, attribution, grounds,
   and other relationships between the appropriate referents.

Sections supply the organizational roots of the element trees, with ordered children.
That containment does not imply AND, OR, causation, or support. Grouping is not a
substitute for other stated relationships.

## Development examples informing this design

These passages illustrate decisions to preserve; they are not gold annotations or a
requirement to reproduce one exact decomposition.

- [Sukoharjo, Ad 2, p123-p126](../deprecated/data/packets/sukoharjo_substantive.json): keep the taxi
  shared across actions. Preserve driving immediacy, direction toward Bonoloyo, and
  intended handover. Preserve the court's stated conclusion and its reference to the
  preceding explanation. An intended handover must not become a completed handover.
- [Bondowoso, Ad 2, p214-p222](../deprecated/data/packets/bondowoso_substantive.json): preserve the
  attributed definition, conduct, court's explicit application, and qualified element
  conclusion. In p220, grandmother's instruction is the stated reason for taking;
  sale and medicine spending belong to the described purpose, while arrest occurs
  before the opportunity to sell. Retain identities, roles, report, and physical evidence.

## Output contract

Use the existing v0.2 core, described in
[SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md):

```text
Final representation
|-- objects: shared referent IDs and labels
`-- sections: source-ordered element discussions
    |-- id and heading
    |-- statements: records containing id and spo
    `-- groups: records containing id, operator, and members
```

Each SPO has `[subject reference, predicate, target]`. String arguments reference
declared objects, statements, or groups; numeric targets are allowed; actual JSON
`null` supports unary predicates. Section IDs identify containers, not claim content.
Group members reference statements or groups, not bare objects. No new semantic
categories, confidence fields, source quotations, or intermediate analyses are added
to the core by this design.

## Checking, correction, and the meaning of final

| Check | Questions |
| --- | --- |
| Structure | Does the JSON match the format? Are IDs unique, references resolved, group members valid, and dependencies acyclic? |
| Meaning | Where did each explicit source meaning go? What wording supports each represented relationship? Are participants, qualifications, and connections preserved? |

Review in both directions: source -> representation checks omissions; representation
-> source checks unsupported additions and changed meaning. Also inspect attachment:
the right detail connected to the wrong event or claim is still a translation error.

Corrections address identified problems and their necessary dependencies, preserving
unrelated content. Retain original attempts and recheck changed representations.
Unresolved problems must remain visible. The precise semantic-review mechanism,
repair eligibility, stopping conditions, and acceptance policy still need specification.

Final means the saved translation result for a run. It does not by itself mean that
semantic faithfulness was established. Record structural outcomes and meaning-review
status separately from the SR core; do not label structural acceptance as semantic proof.

## Realization boundary and remaining decisions

The direct realization uses **one joint initial LLM translation call per prepared
packet**, covering its selected chunks together. Translator v0.9 establishes shared
referents before recursive meaning decomposition and connected graph construction,
then checks coverage and source support. These are instructions inside the same call,
not separately executed stages. The response is only the v0.2 SR JSON. Both revised
fictional demonstrations favor event subjects for event properties. The first retains
alias reuse, intended handover, planned sale/spending and arrest timing; the second
retains a joint sale, its evidence and a cross-section conclusion. See
[PROMPTING.md](PROMPTING.md) and [CODEBASE.md](CODEBASE.md).

One initial translation call does not imply that correction, reconstruction, or
independent semantic review also happen within that call. Additional model work must
be identified separately when deciding the realization and accounting for usage.

The input projection, v0.2 schema, structural validator, and conditional reference repair
remain the existing mechanisms. No independent semantic judge or general semantic
correction stage is added. Source review and unresolved-case acceptance still need
specification beyond the translator's instructed review. The
[seven-case development review](../runs/development/20261022-seven-case-translation-v08/review.md)
records runtime execution, exact source/SR observations, and usage. The longer Sleman
input exposes coverage failures despite a normally completed response.

Further realization choices can follow review of explicitly authorized development
runs. Initial generation, correction, and reconstruction remain distinct responsibilities
even when some conceptual translation steps share one call.

## Foundation

Nugroho, R., Krisnadhi, A., and Saptawijaya, A. (2025). *Large Language Model-Based
Extraction of Logic Rules from Technical Standards for Automatic Compliance Checking*.
Jurnal RESTI, 9(2), 343-356. [DOI: 10.29207/resti.v9i2.6285](https://doi.org/10.29207/resti.v9i2.6285).

The adapted ideas are atomic SPO statements, shared object identity, explicit logical
grouping, and structured representation construction. The court-oriented chunk,
event/claim conventions, and translation-faithfulness objective are project choices;
we do not automatically import the paper's compliance decision procedure.

Additional methodological references for the 29 October decomposition discussion:

- Anuyah, S., Kaushik, M. M., Dwarampudi, K., Shiradkar, R., Durresi, A., and
  Chakraborty, S. (2025). *Automated Knowledge Graph Construction using Large Language
  Models and Sentence Complexity Modelling*. Proceedings of EMNLP, 15515-15539.
  [DOI: 10.18653/v1/2025.emnlp-main.783](https://aclanthology.org/2025.emnlp-main.783/).
- Cetto, M., Niklaus, C., Freitas, A., and Handschuh, S. (2018). *Graphene: A
  Context-Preserving Open Information Extraction System*. Proceedings of COLING:
  System Demonstrations, 94-98. [Paper](https://aclanthology.org/C18-2021/).

Further grounding for the 30 October conventions:

- Del Corro, L., and Gemulla, R. (2013). *ClausIE: Clause-Based Open Information
  Extraction*. Proceedings of WWW, 355-366.
  [Author-hosted paper](https://www.uni-mannheim.de/media/Einrichtungen/dws/Files_People/Profs/rgemulla/publications/delcorro13clausie.pdf).
  Separates identifying relational information from its extraction format. We adapt
  that separation; its English dependency rules are not an Indonesian pipeline.
- Abend, O., and Rappoport, A. (2013). *UCCA: A Semantics-based Grammatical Annotation
  Scheme*. Proceedings of IWCS, 1-12. [Paper](https://aclanthology.org/W13-0101/).
  Provides a precedent for hierarchical semantic units. Our lightweight contracts
  are not UCCA annotations or a substitute for all its categories.
- Yu, J., Khosla, S., Manuvinakurike, R., Levin, L., Ng, V., Poesio, M., Strube, M.,
  and Rosé, C. (2022). *The CODI-CRAC 2022 Shared Task on Anaphora, Bridging, and
  Discourse Deixis in Dialogue*. Proceedings of CODI-CRAC, 1-14.
  [Paper](https://aclanthology.org/2022.codi-crac.1/). Distinguishes identity,
  bridging and discourse deixis; not all reference resolution is entity deduplication.
- Stanford NLP Group. *Stanza: Coreference documentation*.
  [Documentation](https://stanfordnlp.github.io/stanza/coref.html). Mention chains,
  spans and representatives support separating identity annotation from the project's
  chosen full-replacement rendering. We are not adopting Stanza's English model.
