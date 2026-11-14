# Phase 2: the working symbolic representation

Current translation implementations target this same format: direct v0.11 generates
the final SR in one call; direct_compiled v0.1 generates all labels and property trees
in one call, then uses the staged compiler; staged v0.24 keeps five calls. No new SR
field or identity groups are introduced. All three require prepared article/element
membership. Tree compilation checks represented content retention, not source
faithfulness. These single-call revisions have not been run.

## Purpose and current status

The current staged target is SR v0.2: shared objects and ordered sections containing
SPOs and logical AND/OR groups. Identity/coreference clusters are deferred.

```json
{
  "objects": {"adi": "Adi", "rumah_adi": "rumah Adi"},
  "sections": [
    {"id": "u1", "heading": "Uraian unsur", "statements": [], "groups": []}
  ]
}
```

Reuse an existing object ID when the text clearly identifies the same referent.
Keep ambiguous references unresolved and preserve explicit identifying wording and
relationship assertions. Possessions/parts/associated items remain distinct.
Different labels are not automatically merged. These decisions remain source-conditioned;
structural validation does not establish semantic faithfulness.

Staged v0.24 uses five calls: initial flat entity inventory, minimal reference
resolution, division, unpacking and pending labels. Code compiles the final SPOs,
logical groups and literal declarations. The v0.21 identity-group field and sixth
call are removed at the user's request; other prompt improvements remain.

Qualification belongs to the expressed meaning: a source-qualified relation must
not become a stronger unqualified assertion. Preserve qualifying wording within
its predicate, or keep its attachment when the qualified content needs decomposition.
An ID containing a qualifier does not preserve it by itself. Temporal direction
follows the relation, independently of text order or tree nesting. These conventions
use the existing format; they do not add a schema field or downstream inference.

Observation-mode candidates with failed checks remain separate from accepted SRs,
even when their final JSON satisfies structural validation. The mode does not
certify semantic preservation or repair source/graph content.

The direct translator also targets v0.2. Shared readers, verbalizer v0.11 and
reference correction v0.8 retain v0.3 compatibility for saved grouped outputs only.
No historical artifacts are migrated. This revision has source inspection only:
no tests, compilation, prompt/example execution or model calls.

Translation v0.20 leaves SR v0.2 unchanged. Its unpacking instructions explicitly
bind connectors across units, including a nested earlier event and the current
event. Connectors use ordinary edges and shared event IDs; no temporal relation
is inferred from source order alone. Reasoning/cap choices are experiment settings,
not new representation constructs. See the [realization notes](TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline).

Translation v0.19 introduced a naming convention for new event references: ev_ plus
a distinguishing name, e.g. ev_membawa_kamera_01. They remain ordinary entries in the
shared objects dictionary. No kind field, event container or core-schema change is
introduced. People/items/concepts/claim content are not automatically event references.
An intended or negated event may have this prefix; it does not assert completion.
Existing IDs remain valid and are not renamed. Verbalizer v0.8 reads the prefix as a
type hint, using labels/edges for meaning; it continues reading older event IDs.
Unpacking now explicitly checks every slot for hidden predications, with one relation
per edge as its stopping rule. Multiword predicates and identifying phrases can remain
intact. This is a prompt convention, not mechanically certified semantic typing or
atomicity. The subsequent v0.19 translation pilot structurally accepted Sukoharjo and
rejected Bondowoso's missing connector endpoint. Event naming is visible, but source
omissions remain; there was no reconstruction/independent semantic evaluation or
separate automated test suite. Final SR remains v0.2.

Translation v0.18 keeps element reasoning as context and description units as output
locations. Explicit connections can cross units. The model decides the property tree;
code writes its SPOs and AND/OR groups. Model-generated labels complete the pending
objects without changing tree relationships. Final SR v0.2 and the meaning scope are
unchanged. An absent explicit AND group can violate the serialization convention even
when both contents survive; that alone does not prove semantic loss. Code now emits
the agreed groups consistently. No tests/model calls verified this increment.

Translation v0.17.1 uses portable native shape/scalar-ID constraints and complete local
syntax checks, including dictionary IDs and connector targets. Property AND can group the
connecting statements while nested properties are preserved separately; explicit
grouping is still required. This is an encoding convention, not a new semantic construct.
Known standalone connectors need non-null targets. Final SR v0.2 is unchanged.

Translation v0.16 retains connectors during unpacking. Property conjunctions combine
participants; content conjunctions combine propositions/property bundles, using
description refs only as intermediate bookkeeping. Event-to-event connectors remain
ordinary edges. Encoding checks retain tree relationships; no source semantics are
inferred by the validator. Minimal activity labels cannot substitute for explicit edges.
Final SR v0.2 is unchanged; identity grouping remains deferred.

Translation v0.15 preserves division descriptions while unpacking their source into
property trees. Intermediate readable names are not compulsory dictionary records;
encoding owns final object declarations. An optional note clarifies a node without
rewriting the division description. Identity grouping remains deferred; SR v0.2 is
unchanged. See the current realization guide for outputs and validation boundaries.

Translation v0.14 used compact semantic trees during unpacking; final SR v0.2 is
unchanged. Each edge is a relationship, and nested content can be a shared activity
referent. Explicit literal targets are declared by code at encoding. Object identity
grouping/deduplication is deferred, preserving descriptions rather than merging them.

Translation v0.13 separated inventory, references, description division, recursive
unpacking and SPO encoding. Final SR v0.2 remains the target. Decomposition nodes are
inspection records, not automatically semantic objects. Each relationship can be an
atomic SPO; a complete root-to-leaf path can contain multiple edges. The
[current realization](TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline)
documents these handoffs. Implementation has source inspection only, without new
tests or model execution.

This representation is the target of a natural-language translation experiment. It
should preserve the explicit content and stated connections of Indonesian judicial
reasoning in small, readable, reusable statements. A separate verbalizer reconstructs
Indonesian prose from the representation alone.

Phase 2 now supplies a provisional baseline for Phase 3 development. We will revise it
when actual translation results expose a limitation. We do not prescribe a special
graph for every sentence or require one uniquely correct decomposition.

| Layer | Status |
| --- | --- |
| Objects, identified SPO statements, AND/OR groups | Implemented as schema v0.1 |
| Dynamic relations, shared IDs, numeric targets, unary statements, claim references | Supported by the current format |
| General meaning-preservation conventions | Present in the translator instructions; model fidelity still needs review |
| Shared objects with statements organized by element section | Implemented and active as v0.2; translator v0.10 and two synthetic demonstrations are aligned |
| Event/claim distinction and corrected five-case development examples | Applied in translator v0.10, correction v0.7 and verbalizer v0.5; retained translator runs record remaining errors |
| Separate verbalization paragraphs for distinct element sections | v0.5 follows explicit v0.2 sections in completed cases; faithful reconstruction remains a separate concern |
| Predicate opposition tables, extra negation operators, legal inference | Optional further work, not requirements for starting Phase 3 |

[TRANSLATION_PIPELINE_DESIGN.md](TRANSLATION_PIPELINE_DESIGN.md) records the prepared
packet-to-SR procedure. Direct translator v0.10 retains shared referents before
attachment-preserving decomposition and event/claim graph construction in one call.
Its fictional examples demonstrate direct SPOs alongside alias reuse, nested purposes
and event properties, returning only final SR JSON. The v0.10 instructions clarify that
identifying specifications can stay in an entity label while expressed relationships
need edges. Its [v0.10 run](../runs/development/20261026-direct-v010-five-case/review.md)
accepted four SRs structurally but retained meaning errors and destructive repairs;
Bale Bandung's repair created a rejected cycle. No tests or reconstruction were run.
The preceding v0.9
[five-case run](../runs/development/20261026-direct-v09-five-case/review.md) accepted four
SRs structurally and rejected one initial cycle. Source inspection found substantial
meaning errors, so these conventions remain translation targets rather than reliably
achieved behavior. No tests or reconstruction were run.
The earlier v0.8
[seven-case translation-only run](../runs/development/20261022-seven-case-translation-v08/review.md)
exercised the preceding prompt and completed structurally, but source review found meaning
errors. No automated tests were run; the SR schema remains v0.2.

## Research scope

Staged v0.12 targets the same v0.2 core through two calls: entity reference resolution and
nested decomposition already containing explicit SPOs/groups. Its readable registry identifies
entities only; it is not the exhaustive final object inventory. A whole multiword
mention becomes one ID, with its description available beside the resolved text.
Embedded suffixes retain surrounding relational words. Reference resolution now
returns complete minimally rewritten passages without counting positions; the model
performs substitutions and suffix spacing, while code saves an inspection diff.
Structural checks and that diff do not establish semantic fidelity.
Event/claim clauses and referring expressions remain literal for
decomposition to represent using its objects, statements and groups. There is no
first-stage abstract alias or later binding rewrite.

Decomposition uses source-linked nested descriptions with actual statements, groups
and smaller parts. Simple relationships use direct SPOs. Introduce event anchors
only where roles, circumstances, reference or scope require them. Do not force a
reasoning template or infer unstated links. Source order is separate from event time.
Code collects the records, copies section headings and derives source mappings without
interpreting tree edges or renaming readable IDs. Descriptions should distinguish
particular activities without replacing their explicit relationships. Trees and
mappings stay outside the final core; no separate graph-model call remains.

The authorized [coordinate/high-thinking pilot](../runs/development/v11t2h/review.md)
records the current live evidence; no separate automated tests accompanied it.
Earlier v0.7 fictional execution and failed judicial attempts remain
separate evidence. See the [current realization contract](TRANSLATION_PIPELINE_REALIZATION.md#current-implementation-nested-spo-decomposition-v09).

The current subject is substantive theft reasoning under the old KUHP provisions cited
in the selected judgments. Cover taking an item, its ownership, and intention to possess
unlawfully as discussed by the court. The legal analysis of `barangsiapa` is outside the
target for now; minimal identity context may still clarify a referent.

Follow the judgment's actual element divisions. `Ad 2` is an ordinal, not a fixed legal
meaning. Some judgments separate taking, ownership, and intention; others combine them.
Do not manufacture separate conclusions when the court gives one combined conclusion.

Definitions, accounts, evidence, assessments, conclusions, and explicit decisions not
to examine a later element can all be translation content. Preserve their distinctions.
An unproved proposition is different from a proposition stated to be false.

## Foundation in the compliance paper

Nugroho, R., Krisnadhi, A., and Saptawijaya, A. (2025), *Large Language Model-Based
Extraction of Logic Rules from Technical Standards for Automatic Compliance Checking*,
Jurnal RESTI 9(2), 343–356. DOI: [10.29207/resti.v9i2.6285](https://doi.org/10.29207/resti.v9i2.6285).

The paper formalizes technical requirements and matches them against facts describing
a design. Its result is a compliance decision. This project adapts its construction
ideas to faithful judicial-text translation; the immediate output is a representation
and a reconstruction, not an independently derived verdict.

| Paper idea | Use here |
| --- | --- |
| Objects, relations, and values (§2.4, p.346) | Identify referents and express their properties or relationships |
| Atomic SPO statements (§2.5, pp.347–349) | Break content into small statements with consistent references |
| Shared objects and variables (Figure 4, p.347) | Reuse IDs when the text refers to the same thing |
| Explicit combinations and alternatives | Preserve connections without turning an entire paragraph into AND |
| Structured JSON before executable rules (§2.6) | Produce inspectable machine-readable content before reconstruction |

Figure 4 and Table 7 retain qualifications in relations such as
`operates_temporarily_on` and `need_not_to_be_preheated`. That supports a phrase-based
predicate convention. The paper's presented evaluator matches relations; it does not
give a general mechanism deriving contradiction from positive/negative predicate names.

Our JSON containers, statement references, and element-section organization
are adaptations. We do not automatically copy the paper's prerequisite/main-requirement
structure, omission of modals, treatment of OR as XOR, or compliance fallback.

## Supported formats and SPO conventions

The validator retains the earlier v0.1 format with exactly three containers:

```json
{
  "objects": {
    "o_rina": "Rina",
    "o_books": "buku-buku",
    "o_arrest": "penangkapan"
  },
  "statements": [
    {"id": "s1", "spo": ["o_rina", "bermaksud_menjual", "o_books"]},
    {"id": "s2", "spo": ["o_books", "berjumlah", 3]},
    {"id": "s3", "spo": ["o_arrest", "yang_ditangkap", "o_rina"]},
    {"id": "s4", "spo": ["o_books", "belum_dijual_ketika", "o_arrest"]}
  ],
  "groups": []
}
```

This fictional fragment expresses an intended sale, a quantity, and non-sale at the
arrest reference. It does not assert a completed sale.

### Objects: identify what is being discussed

`objects` is the shared dictionary of referents: people, items, events, concepts,
places, times, and other things being discussed. It is not restricted to physical
objects or the grammatical object position. An entry may be a statement's subject or
target. Reuse an ID when identity is supported; separate different referents.

Labels should name referents. Express their relationships through SPO statements,
rather than storing a complete account inside one label. A long item description or
an unresolved name sequence is not automatically an error.

An event entry identifies one occurrence, such as a particular taking or sale. It
belongs in this same dictionary, not a separate event container. Use it when several
participants or circumstances need a common referent. Declaring an event does not by
itself assert that it happened: the source may describe an intended, conditional, or
disputed action. Preserve that status in the connected statements and their attribution.
No fixed list of legal object types is required.

### Statements: express claims and their connections

A record has exactly `id` and `spo`. The triple has three positions:

```text
[subject reference, predicate, target]
```

The subject is an object, statement, or group ID. A string target is also a declared ID;
a number may be a literal target; actual JSON `null` denotes no second argument. IDs
must be unique across the core, and references must resolve without dependency cycles.

Predicates are dynamic Indonesian relation names. Reuse one for the same meaning and
direction. Prefer expressing the source's qualification or assessment directly in the
predicate when that is clear. For example:

```json
{"id": "s_fulfilled", "spo": ["o_element", "telah_terpenuhi", null]}
```

The example assumes `o_element` is declared. Fulfilment need not become a separate
status object. Historical drafts may use property/value encodings; they remain examples,
not the required naming convention for future translations.

The first principle is to construct meaningful, connected S-P-O statements from the
source. One sentence can require several statements. Each predicate must express the
relationship between its actual subject and target; a statement ID is not a pointer
for appending the next words of a sentence.

### Events: connect participants and circumstances of one occurrence

For a source saying that the defendant took a phone from inside a house, declare an
event such as `o_pengambilan_1` alongside the person, phone, and house. Then use:

```text
o_pengambilan_1  --dilakukan_oleh---------> o_terdakwa
o_pengambilan_1  --barang_yang_diambil----> o_handphone
o_pengambilan_1  --dari_dalam-------------> o_rumah
```

Direct v0.9 prefers the event as the subject of its property relations. Earlier actor-
to-event encodings remain readable; they are not rewritten in historical examples.
The event can also receive its stated time or lack of permission. A sale can connect
its seller, sold item, buyer, and price. Keep these details connected to the same
occurrence. Do not merge separate occurrences because their actors or items match.
An ordinary relationship such as `o_handphone --milik--> o_medi` can stay a direct SPO.

This convention replaces the earlier permissive practice of using an action statement
as an event, for example `["s_taking", "dari", "o_rumah"]`. Such an encoding could be
given qualifier semantics, but this project now makes the event referent explicit.
The JSON format remains v0.2; this is a modeling convention, not a new schema field.
The structural validator still accepts any resolved statement reference in a subject
or target position; deciding whether that reference describes the right thing requires
source-conditioned review.

The general pattern of identifying a relation instance and linking its participants
is described by Noy, N. and Rector, A. (eds., 2006), *Defining N-ary Relations on the
Semantic Web*, W3C Working Group Note,
[Pattern 1 and the distinction from statement reification](https://www.w3.org/TR/swbp-n-aryRelations/).
Our Indonesian predicates and JSON serialization are project choices.

### Statement references: describe the claim itself

Use a statement ID when the source discusses a claim: who states it, its stated
grounds, its evidential qualification, or an explicit connection to another claim.
For example:

```text
s_conclusion: o_element --terpenuhi_dan_terbukti--> null
s_attribution: s_conclusion --dinyatakan_oleh--> o_majelis
s_grounds: s_conclusion --berdasarkan--> g_reasons
```

The court states the fulfilment claim, so attribution targets `s_conclusion`, not the
element object. Statement IDs stay in `statements`; do not declare a second object
containing a duplicate sentence. A conjunction of claims may likewise be referenced
as a group, for example to preserve testimony explicitly supporting those findings.

Attach each qualification to what it qualifies. Event time/location belong to the
event; an item's ownership belongs to the item; a claim's source and proof assessment
belong to the claim. For a simple state, prefer a direct predicate, such as
`o_box --terbuka--> null` and `o_box --tidak_terkunci--> null`. Phrase-based predicates
remain available for negation, intention, or other scope that is clear from the source.

### Groups: preserve explicit logical combinations

Groups have `id`, `operator`, and `members`. The implemented operators are AND and OR;
members reference statements or groups, never bare people, items, or event IDs.

AND records explicitly combined claims. OR records a stated alternative. A group does
not itself establish causal order, a legal sufficiency rule, or section membership.
Review the source's alternative scope rather than assuming every occurrence of `atau`
requires exclusive OR. A definition admitting both physical and nonphysical items can
use two inclusion statements; do not weaken those two inclusions into an OR between
claims that each form is admissible.

## Organizing content by element section

The agreed target is shared referents plus separate collections of statements for the
judgment's actual element sections:

```text
Selected case reasoning
  shared objects
  element section A: its statements, connections, and conclusion
  element section B: its statements, connections, and conclusion
  element section C: its statements, connections, and conclusion
```

Preserve section headings and order. A section groups content by where it belongs in
the reasoning; an AND/OR group expresses a relationship among claims. A reference across
sections may identify the same item or an expressly reused finding, but does not make
every earlier statement a ground for every later conclusion.

Verbalization should use distinct paragraphs for distinct element sections while
preserving combined sections as written. Section organization must eventually reach
the verbalizer as part of the represented organization, without supplying original prose.

The active serialization has two root fields: shared `objects` and ordered `sections`.
Each section has `id`, `heading`, `statements`, and `groups`. Statement/group IDs remain
unique across sections; references can resolve across the whole judgment. This is now
implemented as v0.2 technical support. Section IDs identify containers, not propositions;
an element appearing in an SPO must still be represented as a referent in `objects`.
The validator accepts v0.1 and v0.2 as distinct exact formats, rejecting a mixed core.

The [fictional section fixture](../deprecated/data/examples/synthetic_sections.representation.json)
illustrates technical traversal and a group referencing statements from another section.
It predates the event/claim convention and is not its canonical example. Translator
v0.10 and its fictional book/camera demonstrations apply the newer convention in
the same section-based format. Supporting a format is separate from evaluating how
faithfully a model produces it.

## General preservation conventions

- Preserve who did or said what, the affected item, and supported identity links.
- Preserve negation, intention versus completion, permission/necessity, time, quantities,
  attribution, and explicit causal or conditional wording with clear scope.
- Preserve definitions as definitions and case findings as case findings. Avoid turning
  a general explanation into an unsupported fact about this defendant.
- Represent stated conclusions and their stated grounds separately, connected when the
  source supplies that connection. Do not add an unstated bridge to make an argument work.
- Preserve unresolved source ambiguity rather than silently choosing an interpretation.

One sentence may need several statements; several sentences may share referents. The
goal is retained meaning and connections, not an exact statement count or wording.

For negation and time, a predicate such as `belum_sempat_dijual_sebelum` can retain the
qualification and an arrest reference. A similarly named positive predicate does not
automatically contradict it computationally. Any such operation needs reviewed semantics
and matching item, event, and assertion scope. No general prefix-stripping rule is adopted.

## What guides Phase 3

The translator needs the general core contract, preservation conventions, identity reuse,
and the element-section organization requirement. Demonstrations should illustrate
reusable patterns, not supply a target case's hand-built answer.

Prepare exact source selections first. Element boundaries may occur within one XML line
or under misleading document section tags. Five complete substantive selections are now
prepared manually. The initial baseline translates selected sections jointly, once per
judgment. Automated section discovery and cleanup are deferred. Any text normalization
must be versioned separately from the preserved source.

Inspect source → SPO before inspecting SPO → reconstruction. When an output fails:

| Evidence | First place to investigate |
| --- | --- |
| Required context is missing | Selection/input preparation |
| Existing constructs can express the meaning, but the output loses it | Translator |
| Existing constructs cannot express it clearly | Representation convention |
| The representation retains it but prose changes it | Verbalizer |

## Corrected development examples

The [five-case review](../deprecated/data/examples/reviewed_five_case_v02/review.md) starts from the
accepted outputs of the 2026-10-14 development batch and supplies separate corrected
v0.2 examples. Read the selected source, corrected representation, and passage mapping
together. [manifest.json](../deprecated/data/examples/reviewed_five_case_v02/manifest.json) records
the original packet/output hashes, statement mappings, and unresolved source issues.

These are Codex-assisted, source-reviewed development drafts awaiting researcher
confirmation, not independent gold annotations or new model results. No verbalization
of them has been run. They are not loaded by the translator as demonstrations. Original
run artifacts and source packets remain unchanged.

The examples apply the same conventions across the cases: connect the actual action
participants, distinguish action occurrences from statements, preserve explicit evidence
and grounds, retain qualifications, and keep source variants visible. A passage mapping
provides traceability, not a guarantee of exhaustive or correct meaning preservation.

## Remaining work and limits

The v0.2 pipeline passed its earlier offline checks and completed the five-case
2026-10-14 development batch. Its accepted outputs still contain meaning errors.
The corrected examples clarified the target first applied by translator v0.7, correction
v0.7 and verbalizer v0.5. Their two fictional demonstrations remain separate from the
five corrected case answers. Focused offline checks passed. The
[2026-10-20 development review](../runs/development/20261020-five-case-events-v07/review.md)
records four completed cases and one failed correction; accepted outputs still omit or
change meaning. Correction v0.7 now proposes restricted edits for deterministic assembly,
verified offline and used in the subsequent
[five-case live batch](../runs/development/20261020-restricted-edits-v07/review.md). All five
completed, but some repairs erased meaningful targets by replacing them with `null`.
This is a repair-quality problem; scope checks do not establish semantic faithfulness.
The remaining work is:

1. Review the corrected drafts and any unresolved source interpretations.
2. Improve the translation, correction, and reconstruction components using the recorded
   errors, then assess the changes in a separately approved run. Reference correction
   alone cannot repair meaning.
3. Revise the representation when a reviewed example demonstrates a limitation; avoid
   adding constructs solely for hypothetical sentences.
4. Finalize the source selection, comparison conditions, evaluation rubric, and any
   training-data production procedure before the full experiment.
5. Freeze the protocol before held-out evaluation, splitting data by judgment.

The current system checks structural usability and provides source-free reconstruction.
Neither establishes complete semantic faithfulness, logical entailment, legal correctness,
or independent verdict prediction. The retained five-case batch is development evidence;
original judgment PDFs and independent semantic annotations have not been verified.
