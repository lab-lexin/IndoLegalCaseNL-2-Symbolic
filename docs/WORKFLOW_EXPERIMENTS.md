# Faithful translation: research questions and workflow handover

Design checkpoint, 18 November 2026. This document defines the translation method
and maps it to the proposed RQ2 comparisons. Existing configuration IDs are kept
so saved runs remain identifiable.

## From judicial passages to the target representation

The translation starts with a prepared packet of judicial reasoning. It carries
ordered passage IDs and text, with article and legal-element membership already
assigned. Code derives the fixed output sections from that membership, including
shared reasoning where present. Translation preserves the explicit meaning of
the selected passages without omission, alteration or unsupported addition.

The final symbolic representation (SR) has one object dictionary and ordered
sections containing subject–predicate–object (SPO) statements and groups.

- Dictionary entries associate IDs with source-supported labels. Reuse an ID
  where the source supports the same referent. Similar names alone are
  insufficient evidence of identity.
- A direct SPO expresses a relationship that fits in one statement. An event
  node gives several statements a shared subject when they describe the same
  occurrence, for example its actor, object and destination.
- AND/OR groups preserve coordination and alternatives at the scope expressed
  in the passage. An OR between two recipients belongs to that participant
  choice. An OR between two accounts must keep each account together.
- Attribution, qualifiers, explicit connectors and their attachments belong
  in the represented content. A legal conclusion is included when the text
  states it. The scope is translation of the passage.

## C, D and U as translation responsibilities

Reference resolution handles identity across mentions. Division handles the
boundaries of the content to represent. Unpacking handles relationships and
scope within and across those descriptions. An LM can perform these jointly or
return intermediate artifacts for later calls to consume.

| Responsibility | Input when separately executed | Required output |
| --- | --- | --- |
| **C — Coreference resolution** | Original selected passages and their fixed sections | An initial entity dictionary and the full passages with supported reference substitutions. Preserve passage IDs, order and wording outside the substitutions. Leave unresolved references ambiguous. |
| **D — Division** | Reference-resolved text, entity dictionary and fixed sections | Ordered descriptions with exact source fragments from the resolved passages. Each covers a main predication and the dependent wording needed to interpret it. A description can cover part of a passage or span passages. The full reasoning stays available for connections across descriptions. |
| **U — Relational unpacking** | Full resolved reasoning, dictionary and source-linked descriptions | Relationship trees attached to those descriptions, plus labels for newly introduced semantic IDs. Preserve qualifiers, attribution, connector direction and AND/OR scope. A tree can contain a single relationship or several connected statements. |
| **Deterministic compilation** | Labeled trees and fixed section ownership | Merge dictionary entries, allocate IDs for explicit literals, convert edges and combinations into SPOs and groups, and validate the assembled SR. |

The table defines the proposed handoffs. In the existing five-call staged system,
C runs as entity extraction followed by reference resolution, D runs once, and
U runs as unpacking followed by labeling pending IDs. C labels the referents it
identifies in the text. U can introduce further nodes, including events that
need labels to identify the activity described by their edges. The label belongs
to U's completed output whether the model provides it with the tree or in a
dedicated call. Code checks dictionary coverage and can declare explicit
`{value: text}` literals. A bare undeclared semantic ID requires a supplied label.

### Worked example

Two fictional passages in the same prepared section `a1_u2`.

> **p1** Adi membawa kamera dan tas ke rumah Budi.  
> **p2** Ia belum menjual kamera itu.

C declares `adi`, `kamera_1`, `tas_1` and `rumah_budi`. It preserves p1 and can
resolve p2 to `adi belum menjual kamera_1.` The camera in both passages has the same
ID. D returns these excerpts from the resolved text in source order:

| Description | Passage ID | Exact excerpt |
| --- | --- | --- |
| Carrying | p1 | `Adi membawa kamera dan tas ke rumah Budi.` |
| Selling | p2 | `adi belum menjual kamera_1.` |

The first keeps both objects and the destination with the carrying predication.
The second keeps `belum` with selling.

U gives the carrying event the label `membawa` and uses one event ID for all
its properties. The selling description fits in a direct relationship.

```text
ev_membawa_1 (label "membawa")
  pelaku → adi
  objek  → AND(kamera_1, tas_1)
  ke     → rumah_budi

adi
  belum menjual → kamera_1
```

Compilation yields these statements in `a1_u2` and puts the labels in the shared
dictionary. The IDs below are illustrative.

| Statement | Subject | Predicate | Object |
| --- | --- | --- | --- |
| s1 | ev_membawa_1 | pelaku | adi |
| s2 | ev_membawa_1 | objek | kamera_1 |
| s3 | ev_membawa_1 | objek | tas_1 |
| s4 | ev_membawa_1 | ke | rumah_budi |
| s5 | adi | belum menjual | kamera_1 |

The section contains `AND(s2, s3)` for the two objects. This group follows
the coordination in p1. The second passage preserves non-completion of sale.

## RQ2 comparison design

See the [configuration and prompt design](RQ2_CONFIGURATION_DESIGN.md) for the
call-by-call contracts, prompt wording and controls for each condition.

**RQ2. How do different LM implementations of C, D and U affect final
translation faithfulness and resource use`** Compare within one declared model,
provisionally Qwen 9B. The findings apply to that model and tested conditions.
RQ1 still compares model capability under common direct generation. RQ3 compares
the same direct student before and after silver-supervised fine-tuning.

### RQ2a. How should the translation steps share model calls`

Compare a0 (direct SPO), a1 (direct labeled trees), a2 (coreference, division,
unpacking with labels) and a3 (five separate calls). a0 emits the final SR.
For the other three workflows, code builds the final SR from labeled trees.

### RQ2b. How much content should one unpacking call produce`

Compare a3's case-wide unpacking with b1's section-by-section unpacking.
Both receive the entire case at unpacking time. b1 produces only the target
section's trees per call and merges them before labeling.

### RQ2c. Does a bounded expansion pass help`

Compare a3's completed trees in one response with c1's draft and optional
expansion. The original selection, preparation and labels are shared.

All RQ2 conditions measure final SR faithfulness through the same fixed
source-free verbalizer and source/reconstruction judge. Report completeness,
support, partial/uncertain decisions, output coverage and resource use.
Structural acceptance and evaluator availability are separate outcomes.
Intermediate artifacts support diagnosis of errors. The comparisons assess the
effect of a procedure on the final output. Claims about individual intermediate
accuracy would need a separate assessment.

## Active call plans

See the [configuration map](RQ2_CONFIGURATION_DESIGN.md) for the six active
workflows. a3 supplies the baseline for the section and progressive comparisons.

### b1 Section-focused unpacking

Keep coreference and division global. Each unpacking call receives all reasoning
and descriptions together with the target section and exact target roots. Return
only its target trees. The runner assembles the trees across sections, then runs
global labeling and compilation. Newly introduced IDs are section-scoped. Shared
entity IDs from the dictionary remain available to each section. Invocation keys
such as `translation_unpacking__a1_u2` have separate checkpoint and usage records.

### c1 Draft and optional expansion

Keep coreference, division and labeling global. Build draft trees and mark any
subtrees that still need decomposition. Make a single additional expansion call
when targets are present and then label and compile the combined trees.

## Checks and continuation

- Common: input integrity, JSON readability and final SR structure/reference checks.
- C: entity-dictionary shape; fixed passage inventory; line-break and _unk_ counts;
  text-difference audit. Substitution correctness remains unverified.
- D: fixed sections, exact resolved source excerpts, lexical coverage, order/overlap.
- U: required roots, valid tree edges/targets/combinations and acyclic content refs;
  pending semantic IDs are collected, not automatically labeled.
- Labels/compiler: requested labels, tree-edge/group retention, applicable _unk_
  presence, and final SR validity. Direct SR has no tree/source-excerpt audit.
- Observation continues only with consumable data; unusable structure still blocks.
  Retained errors produce diagnostic candidates, currently excluded from automatic
  verbalization/judging. Report all selected-case denominators and assessment coverage.

No deterministic check certifies faithful source interpretation, atomicity, correct
temporal direction or complete connector preservation. Do not replace these with
word-list checks. Judge/verbalizer credibility and a reviewed source-to-SR sample
remain required supporting evidence.

## Configurations and ownership

The [validation pilots](../configs/experiments/workflow-study/README.md) use the
validation100 sample. The [RQ2 configs and serving plans](../configs/experiments/rq2/README.md)
use the same Qwen 9B profile across six workflows on test100, with observation
enabled, correction disabled and eight concurrent cases. The main plan runs
a0, a1, a2 and a3. The full plan adds b1 and c1.

The registry is `translation/registry.py`. Each workflow's call plan is its file
in `translation/workflows/`; `translation/runner.py` records and validates handoffs. Reruns of historical
experiments require a compatible checkout and configuration fingerprint.

## Remaining decisions

- Freeze main model/workflow membership, data budget and an untouched final holdout.
  Approximately 100 shared cases is a provisional budget choice, not power assurance.
- Keep comparative source information, target conventions, evaluation and repair
  policy matched; report per-call and total generation allowances and actual usage.
- Qwen-only workflow findings are conditional on that model, not all SLMs.
- Measure how often progressive unpacking requests expansion and its effect on
  faithfulness and resource use. Per-description unpacking still needs a design
  for identity and connections across descriptions.
- Reference-without-rewrite and inference-budget comparisons remain optional.
- Keep the exploratory `test_100` runs separate from a final held-out evaluation.
  The prior Qwen W1/W3/W4/W5 plan processed its four conditions with case failures.
  Translation run status alone does not establish semantic faithfulness.
