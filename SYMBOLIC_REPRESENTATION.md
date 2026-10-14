# Phase 2: the working symbolic representation

## Purpose and current status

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
| Shared objects with statements organized by element section | Implemented and active as v0.2; translator v0.6 and two synthetic demonstrations are aligned |
| Separate verbalization paragraphs for distinct element sections | v0.4 verbalizer instructions read explicit v0.2 sections; model behavior needs evaluation |
| Predicate opposition tables, extra negation operators, legal inference | Optional further work, not requirements for starting Phase 3 |

## Research scope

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

Use concise labels for people, items, events, concepts, places, times, and other
referents. Reuse an ID when identity is supported; separate different referents.
Labels should name things rather than conceal a complete narrative.

An event ID is useful when several details refer to one occurrence. A concept can also
be an object, but describing a general concept does not assert that a particular event
occurred in the case. No fixed list of legal object types is required.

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

An identified statement can be referenced by another statement to connect its explicit
time, place, attribution, qualification, or grounds. Choose this or an event reference
when it clarifies scope; neither requires extra attributes on every statement.

### Groups: preserve explicit logical combinations

Groups have `id`, `operator`, and `members`. The implemented operators are AND and OR;
members reference statements or groups, never bare people or items.

AND records explicitly combined claims. OR records a stated alternative. A group does
not itself establish causal order, a legal sufficiency rule, or section membership.
Review the source's alternative scope rather than assuming every occurrence of `atau`
requires exclusive OR.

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

The [fictional section fixture](data/examples/synthetic_sections.representation.json)
illustrates the format and a group referencing statements from another section. The
current translator v0.6 and its demonstrations now request this section-based format.
Supporting a format is separate from evaluating how faithfully a model produces it.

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

## Remaining work and limits

Translator instructions and two synthetic demonstrations are aligned with v0.2. The
remaining work is:

1. Verify the aligned pipeline offline as a separately approved work item.
2. Run and review the five manually prepared substantive-element inputs listed in
   [data/selection_manifest_substantive.json](data/selection_manifest_substantive.json).
3. Revise the general prompt and demonstrations, inspect outputs, and record failure types.
4. Justify any representation extension with an observed limitation rather than a new
   hypothetical sentence; revisit this document when that evidence warrants a change.
5. Select a few operations or controlled edits to assess representation adequacy separately
   from translation quality and reconstruction.
6. Freeze the representation, prompts, settings, and review procedure before held-out
   evaluation, splitting data by judgment.

The current system checks structural usability and provides source-free reconstruction.
Neither establishes complete semantic faithfulness, logical entailment, legal correctness,
or independent verdict prediction. The retained five-case batch is development evidence;
original judgment PDFs and independent semantic annotations have not been verified.
