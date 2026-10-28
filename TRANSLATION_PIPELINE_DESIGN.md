# Translation pipeline design: prepared packet to final SR

Status: working design updated on 26 October 2026. Translator v0.10 retains shared
referent resolution/minimal mention substitution before connected decomposition and
graph construction inside one direct call. It returns only the existing v0.2 SR.
V0.10 adds direct-SPO priority, an entity-label/relationship boundary and role/group
construction guidance. The [v0.10 run](runs/development/20261026-direct-v010-five-case/review.md)
accepted four SRs structurally and rejected one correction-created cycle; source
inspection found serious remaining errors and repair damage. No tests or reconstruction.
The preceding [v0.9 five-case run](runs/development/20261026-direct-v09-five-case/review.md) accepted
four SRs structurally and rejected one initial cycle; source review found substantial
meaning errors. No automated tests or independent semantic judge were run. The preceding
v0.8 seven-case run completed
structurally, while source review found meaning errors and damaging repairs.
Semantic-review and general repair policies below remain design work.

[TRANSLATION_PIPELINE_REALIZATION.md](TRANSLATION_PIPELINE_REALIZATION.md) connects
this design to the working referent-substitution, decomposition-tree and SPO outputs,
plus direct/staged system selection and independent model execution. The direct system
and injected model-runtime boundary are implemented. Staged v0.1 now implements three
initial calls, code-applied referent substitutions, saved decomposition and graph
mappings, and deterministic v0.2 assembly. The first authorized three-case run rejected
all reference outputs; downstream stages remain unexercised. No fixes, reruns or tests.
See [the run review](runs/development/20261027-staged-v01-hard-three/review.md) and the linked realization guide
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
Understand the input and identify its reasoning chunks
        |
        v
Establish shared referents / minimally substitute mentions
        |
        v
Decompose each chunk into smaller meanings and their connections
        |
        v
Construct SPOs using shared referents
        |
        v
Assemble the complete representation
        |
        v
Check -> correct identified problems -> check again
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
elements. A chunk is a focused reading context, not a declaration of independence:
people, items, events, and expressly reused findings may be shared across chunks.

A line or packet passage is a source location, not necessarily a meaning boundary.
One passage can contain two element sections, and one section can span many passages.

## The conceptual procedure

| Responsibility | Work | Result |
| --- | --- | --- |
| 1. Understand the packet and establish referents | Read actual element boundaries, headings, order and context. Resolve supported mentions into shared objects before decomposition, using minimal substitution without paraphrasing verbs or connectors. | Source divisions and a shared referent dictionary, extended when later decomposition reveals more referents. |
| 2. Decompose each chunk | Separate expressed relationships while preserving what qualifies what and how the pieces connect. Revisit smaller parts when they contain further relationships. | Smaller meanings with their qualifications and connections intact. |
| 3. Construct connected SPOs | Choose direct relations, event objects, or claim references. Reuse supported identities and equivalent predicates. Encode explicit combinations or alternatives. | Connected SPO statements and any required AND/OR groups. |
| 4. Assemble the case representation | Organize statements and groups into the source's element sections, using shared objects across the case. | One candidate representation in the agreed v0.2 format. |
| 5. Check and handle problems | Check structure and compare represented meaning with the source. Correct identified problems while preserving unrelated content; check the result again. | Final SR and separate information about completed checks and unresolved issues. |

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

Reuse an ID when identity is supported. Repeated participants or matching labels alone
do not establish the same event. Reuse a predicate for equivalent meaning and direction,
without merging different qualifications. Preserve unresolved ambiguity or conflicting
source descriptions rather than silently selecting an interpretation.

### Connect the pieces

Connections have three main forms:

1. **Shared identity:** statements reuse the same supported object, event, or claim ID.
2. **Explicit combinations or alternatives:** AND/OR groups combine statements or
   groups at the source's intended scope.
3. **Other stated relationships:** SPOs express purpose, timing, attribution, grounds,
   and other relationships between the appropriate referents.

Sections organize content by its place in the judgment. They do not imply AND, OR,
causation, or support. Grouping is not a substitute for the other stated relationships.

## Development examples informing this design

These passages illustrate decisions to preserve; they are not gold annotations or a
requirement to reproduce one exact decomposition.

- [Sukoharjo, Ad 2, p123-p126](deprecated/data/packets/sukoharjo_substantive.json): keep the taxi
  shared across actions. Preserve driving immediacy, direction toward Bonoloyo, and
  intended handover. Preserve the court's stated conclusion and its reference to the
  preceding explanation. An intended handover must not become a completed handover.
- [Bondowoso, Ad 2, p214-p222](deprecated/data/packets/bondowoso_substantive.json): preserve the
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
[seven-case development review](runs/development/20261022-seven-case-translation-v08/review.md)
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
