# How translation instructions become a run

Read [SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md) for the general target.
This document explains the implemented prompting mechanism, section organization,
and the boundary between instructions and evaluated model behavior.

## Reconstruction evaluation prompts and execution

`evaluation/prompts.py` compiles the v0.1
[reconstruction judge](../spo_legal/evaluation/prompt_templates/reconstruction_judge.md)
from the full original source text and an actual reconstructed candidate. It uses
the shared `CompiledPrompt` and records template/input hashes, keeping instructions
separate from the two text fields. The compiler itself performs no model calls.
`evaluation/procedure.py` now uses the compiled prompt through shared recorded calls
with an independently configured judge. `evaluation/schema.py` provides native JSON
constraints and local evidence/consistency checks; there is no semantic correction.

The template asks the LLM to assess completeness/support directly and return binary
verdicts with explicit abstention, brief reasons, evidenced findings, and uncertainty
notes. No per-example checklist, mandatory discrepancy taxonomy, or content-retention
percentage is required. Evidence is quoted exactly; empty lists indicate absent
expressions. The [direct SR prompt](../spo_legal/evaluation/prompt_templates/sr_judge.draft.md)
is a draft only, with no callable compiler. Its graph interpretation must be refined
alongside the evolving SR conventions before activation.

See [EVALUATION_DESIGN.md](EVALUATION_DESIGN.md) for the response contract/example,
and [EVALUATION_EXECUTION.md](EVALUATION_EXECUTION.md) for standalone/integrated
configuration, artifacts and summaries. The increment has source inspection only;
no tests, compilation, prompt execution or model calls accompanied it.

## Staged prompts

Current staged prompts are v0.18. Each element's source and description units are
displayed together. Division prefers manageable dependent continuations with their
antecedent; unpacking reads the whole element and can put a connector edge on another
unit's event. Leading connectors require identifying both endpoints, not a unary cue.
Participant/predicate roles and modifier attachment are illustrated directly.

The final template encoding.md now requests only new_objects labels for exactly the
pending IDs. It requests no SPOs, placements or groups. Code compiles those records
from the accepted tree. Eight fictional chains have label-only final responses;
they demonstrate both a leading selanjutnya in another unit and a dependent relative
continuation kept together. These are authored examples, not evaluated model outputs.
Prompt/schema versions are bumped. No tests, compilation, fixture/prompt execution or
model calls accompanied implementation. The subsequent authorized
[v0.18 run](../runs/development/v18t2di_none/review.md) structurally completed both cases.
The previous empty selanjutnya endpoint is absent, but role/atomicity/purpose errors
remain. There was no reconstruction or independent semantic evaluation.

Previous staged prompts were v0.17.1. Shorter task instructions kept the same five calls
and tree forms. ID/literal examples explicitly distinguish readable references from
free text. Native schema handles basic shape/scalar-ID patterns; local checks additionally
enforce dictionary IDs, nonblank text, unique members and known-link target rules.
Property AND groups can cover connecting SPOs while nested details remain outside
and are checked separately. Missing groups still fail. Two of seven chains target the
observed format and grouping errors. Context/semantic constraints are distinguished
from basic schema syntax. DeepInfra rejected v0.17's propertyNames before generation;
v0.17.1 removes that provider requirement. No separate automated tests were run.

Previous staged prompts were v0.16. Capture source connectors while constructing the
connected tree, before recursively expanding targets. Source review afterwards checks
existing links; it does not postpone their creation. Root content AND/OR and same-section
content refs now complement participant-target conjunctions. Encoding must preserve
tree predicates, endpoints and full conjunction contents; a deterministic retention
check rejects omissions. Seven fictional chains include these forms and cross-root
event sequence with an intended sale. New activity labels remain minimal source heads.
No tests, compilation, fixtures or live calls accompanied this increment.

Previous staged prompts were v0.15. Division descriptions remain fixed, and unpacking
breaks down their source excerpts into id/edges property trees, recursively when needed.
Optional node note is a clarification, not a dictionary description. No sources output
or per-child quotations are requested. Unknown intermediate names are pending declarations
for encoding, which owns all new final object labels. Dictionaries are flat throughout.
The reference template includes an explicit supported-substitution example. Five connected
examples demonstrate these handoffs, including the two previously confusing failure cases.
No tests, compilation, fixture/prompt execution or model calls accompanied this increment.
See the [current contracts and inspection files](TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline).

Previous staged prompts were v0.14. Division identifies semantic descriptions, with
examples splitting several activities inside one punctuation-free passage. Unpacking
uses compact id/description/edges trees and a separate sources dictionary. Participants
and qualifications share one edge representation. Encoding stays an LLM call; code
declares explicit literal values and keeps raw missing IDs invalid. Four connected
chains demonstrate the handoffs. No tests, fixtures, compilation or model calls were
run for this change. See the [current contract](TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline).

Previous staged prompts were v0.13. Five separate templates implement entities,
references, division, unpacking and encoding; final SR v0.2 and source-free verbalizer
v0.6 remain. Each call has its own schema and five connected fictional examples.
Inventory establishes explicit identities; reference resolution uses that fixed list;
division returns exact excerpts; unpacking exposes relationships/scope; encoding returns
SPO/group placements. External context is not included. Uncertain references stay literal.
See the [current stage I/O guide](TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline).
This implementation has source inspection only; no tests, prompt compilation, fixtures
or model calls accompanied it. The following v0.12 notes describe the preceding method.

Previous staged prompts were v0.12; the source-free verbalizer was v0.6. References returns
entity-only `referents` and full minimally rewritten `passages`. Whole multiword mentions still
become one readable ID. Embedded entity references are resolved first, followed by
remaining mentions, within a single response. Decomposition returns
recursive source-linked units ALREADY containing explicit SPOs/groups, new_objects
without abstract referent_bindings. Event/claim text remains available for decomposition
to resolve in the full discussion. Code derives ownership mappings and collects
the final SR without a graph model or numeric ID renaming. Four fictional chains
illustrate the handoffs. See the
[current contracts](TRANSLATION_PIPELINE_REALIZATION.md#current-implementation-nested-spo-decomposition-v09).
The authorized [Morph/direct-rewrite pilot](../runs/development/v12t2morph/review.md)
records v0.12 live evidence and limitations. The preceding
[coordinate/high-thinking pilot](../runs/development/v11t2h/review.md) is historical.
No separate automated tests accompanied these runs.
The earlier milestones below retain the versions and limitations of their own runs.

The current Morph pilot requests low reasoning for translation_references through
model.stage_generation_configs while retaining high reasoning globally. This is a
recorded generation override, not an instruction to emit a chain of thought. The
reference prompt specifically prohibits paraphrasing, spelling cleanup, inferred
ownership, predicate changes and numerical locations. It asks for unchanged text
when resolution is ambiguous. All four demonstrations have rewritten-text outputs;
their downstream inputs are still derived from those responses by the compiler.

`--translation-system staged` selects two initial calls with separate response
contracts, templates, versions/hashes, requests/responses and usage. The first authorized
[three-case attempt](../runs/development/20261027-staged-v01-hard-three/review.md) rejected
all reference outputs for overlap/nonexistent occurrences. Downstream stages were
unexercised in that attempt; no fixes, reruns, tests or reconstruction accompanied it.

| Template under `translation/staged/prompt_templates/` | Responsibility |
| --- | --- |
| `references.md` | Entity registry and complete passages changed only through supported reference substitutions; code checks structure and saves a diff audit |
| `decomposition.md` | Read the whole discussion, recursively unpack descriptions and produce their explicit SPOs/groups with exact spans and preserved scope |

The decomposition prompt orders the operations: read fixed scope -> identify coherent
descriptions -> apply direct-SPO sufficiency -> recursively unpack attachments -> write
explicit connections -> inspect omissions/additions. It requests structured results,
not a free-form reasoning essay. Large event/state descriptions get readable IDs and
concise distinguishing Indonesian labels; relationships remain explicit SPOs.

The response has new_objects and sections. Each section has its supplied id and units;
each unit has id, source_fragments, statements, groups and parts. Parent source spans
enclose their child spans, with overlap allowed; sibling order follows the source.
The first-stage schema/parser permit only kind entity and label, without antecedents.
Event/claim aliases and referent_bindings are no longer accepted. Section headings
and mappings are supplied by code. Recursive
schema references use a compact $defs/unit contract, not a fixed maximum tree depth.

The four fictional chains cover direct SPOs and court attribution; cross-line activity
descriptions, purpose/non-completion, suffixes and _unk_; literal claim anaphora plus
a conditional AND group; and inner/outer entity spans in rumahnya, mesin mobil and
penasehat hukum nya. Later rumah tersebut can name the house while the earlier
possessor substitution retains rumah and its relationship. The old graph-model
prompt is no longer loaded or retained.

Each follows task -> input -> procedure -> preservation rules -> output format -> final
inspection. Few-shot mode includes four fixed fictional chains from `examples.json`;
the compiler derives each later example's input from earlier outputs. Zero-shot omits
those demonstrations. Corrected development-case answers are not supplied.

The first model sees clearly labelled original context/passages and fixed scope.
It returns complete minimally rewritten text, without numeric locations or tags. The
prompt permits only supported entity substitutions and necessary suffix spacing;
unselected spelling, numbers, predicates, connectors, whitespace and _unk_ must stay.
Code checks passage IDs/order, line breaks and unknown-marker counts, then saves a
token/whitespace-aligned diff in rewrite_audit.json. It does not use that alignment
to apply edits, repair text, or certify semantic correctness. The
second model now sees only resolved text/context with shared referents. The graph model
was used only by earlier three-call versions. Original text is retained
outside downstream requests for inspection. The v0.4 milestone used all three prompts at v0.4. Reference
response contract v2 uses objects/passages, with optional context and issues; tags must
not nest and ordinary mentions cannot cut words. Exact copying does not prove correct
antecedents or mention boundaries. The [later annotation run](../runs/development/20261027-annot2/review.md)
received three normal responses (28,597 tokens), all rejected at references: nested
tags, an inserted comma and a deleted word. Local path recovery is recorded separately;
no paid response was repeated. No code/prompt fixes or automated tests were performed.
Both that attempt and the prior v0.1 run left decomposition/graph unexercised.
Reported source links/mappings and structural checks do not prove semantic fidelity.

### Prepared article and element scope (v0.4)

The first input now includes the packet's prepared `analyses` membership. The compiler
displays article/charge analyses and fixed element sections around the unchanged passage
text. Context is still separate. Code carries the index through reference rendering;
the model returns only objects and annotated passages, not a replacement hierarchy.
Decomposition receives that same structure around resolved text and must use the supplied
section IDs, container headings and passage membership exactly. Structural checks reject
merging sections, changing their order/headings, or moving a unit into another section.
Graph input contains the index and checked decomposition, without original source text.

Article-level target text outside element blocks stays in ordered shared-text sections.
Multiple jointly examined provisions and combined elements remain together as prepared.
Container headings retain article/charge context; neutral shared-text labels are metadata,
not source quotations. The final SR schema remains v0.2, with these sections and one
shared case-wide object dictionary. Structural scope does not prove correct antecedents.

The two fictional chains now include prepared scope. The second demonstrates `unsur ini`
resolving to different element objects across Ad 2 and Ad 3 while reusing the same camera,
owner and court. Reference/decomposition/graph response shapes are unchanged. Older
packets without an index must be explicitly prepared; the staged system does not guess
boundaries. See [six structured development inputs](../data/development/staged/README.md).

Staged calls default to 24,576 maximum output tokens, configurable with
`--max-output-tokens`; direct and standalone verbalization retain 8,192 by default.
The shared request carries this neutral setting into Gemini's `maxOutputTokens`, and
run/batch settings record it. V0.4 received source inspection only: no tests, fixture
execution, prompt-compilation checks or model calls. The latest execution evidence is
the [v0.3 three-case run](../runs/development/20261027-a3/review.md): one complete staged SR
with semantic problems, one reference rejection and one decomposition token cutoff.
Correction remains disabled by default; no intermediate repair was added.

### Reference prompt revision after the annotation run

V0.3 makes the exact marked span the basis for selecting an antecedent. In
`buahnya`, the whole phrase can denote fruit while `nya` refers to its tree;
`buah<ref id="o_pohon" form="suffix">nya</ref>` preserves that distinction. Relational
heads such as `nenek`, `pemilik`, `penasehat hukum` and `kata kata` stay in the passage
when the embedded reference is annotated. The prompt asks for safe flat substitutions,
not exhaustive nested mention markup. Uncertain identities remain unmarked with an issue;
conflicting identifying details must not be merged into a slash-separated label.

The two fictional chains now demonstrate these decisions, standalone `nya`, and exact
copying of an unpunctuated judicial-style passage. Their decomposition and graph outputs
retain the same relationships through the later handoffs. All three prompt versions
advance because the shared examples changed; only the reference instruction template
changed in this revision. Response contracts, validators, call boundaries, token limits,
and correction controls are unchanged. This revision has received source inspection
only: no automated tests, prompt-compilation checks, or model calls.

The distinction between a clitic and its host is supported by the Indonesian system in
[Artari et al. (2021), section 3.7](https://aclanthology.org/2021.ranlp-1.10/), which excludes
the host phrase from antecedent candidates for its clitic. Annotation conventions vary:
[ezCoref (2023)](https://aclanthology.org/2023.findings-eacl.24/) discusses possessive and
containing noun-phrase mentions. Flat annotations here are a substitution-contract choice,
not a claim that nested mentions are linguistically invalid. These papers motivate the
distinction; they do not establish the correctness of this prompt. Exact copying remains
a separate model requirement checked by code. [Gan et al. (2025)](https://aclanthology.org/2025.sigdial-1.25/)
address regeneration/alignment errors with a different controlled generation procedure;
that procedure is not implemented here.

Staged defaults to no correction. Explicit `--correction` enables existing final-SR
reference repair only; intermediate-stage repair is not implemented. Batch stopping is
independent: `--no-stop-on-failure` continues to the next case while dependent stages of
the failed case remain unrun. See the realization guide for the full contracts.

## Direct-system background

```text
Prepared passage IDs/text + marked context
     + general instructions + optional fixed demonstrations
                         ↓
           shared objects / ordered sections
             (SPO statements and groups)
                         ↓
          structural checks and eligible reference repair
                         ↓
                 validated core only
                         ↓
             source-free verbalizer → review
```

## The instructions actually loaded by the code

| Resource | Responsibility | Current version |
| --- | --- | --- |
| [Translator](../spo_legal/translation/direct/prompt_templates/translator.md) | Direct SPO first, entity/relationship separation, shared referents, connected decomposition and role/source audit | 0.10 |
| [Synthetic examples](../spo_legal/translation/direct/prompt_templates/examples.json) | Two fixed fictional input/output demonstrations | Simple carrying plus nested purposes; simple conceptual inclusions plus joint sale/evidence/conclusion |
| [Reference correction](../spo_legal/correction/prompt_templates/reference_correction.md) | Proposed edits for flagged records and necessary additions; Python checks scope and assembles the SR | 0.7 |
| [Verbalizer](../spo_legal/reconstruction/prompt_templates/verbalizer.md) | Reconstruct supplied wording and explicit links; preserve scope without completing or repairing the SR | 0.7 |

Templates are package resources, not an explanatory copy. Each component's `prompts.py` loads
their actual text and records versions and hashes. The 2026-10-14 development batch
used translator 0.6, correction 0.5 and verbalizer 0.4. The
[2026-10-20 development run](../runs/development/20261020-five-case-events-v07/review.md)
used translator 0.7, correction 0.6 and verbalizer 0.5: four cases completed and one
failed correction validation. Source review still found meaning errors. Correction 0.7
also completed a [five-case live batch](../runs/development/20261020-restricted-edits-v07/review.md).
All five completed structurally; repairs still erased meaningful arguments in two cases.
The SR schema remains v0.2.

Translator v0.8 was the first realization of
[TRANSLATION_PIPELINE_DESIGN.md](TRANSLATION_PIPELINE_DESIGN.md). It adds an explicit
decomposition step and extends the book example with a purpose-linked handover. The
camera example remains the second pair. After source inspection, the authorized
[seven-case translation-only batch](../runs/development/20261022-seven-case-translation-v08/review.md)
exercised this revision. All cases completed structurally; source review found meaning
errors, destructive corrections, and broad omissions in Sleman. No automated tests or
independent semantic judging were run.

Translator v0.9 updates the direct call to follow
[TRANSLATION_PIPELINE_REALIZATION.md](TRANSLATION_PIPELINE_REALIZATION.md): establish
shared referents before decomposing, interpret mentions through those IDs without
paraphrasing source clauses, retain attachments recursively, and construct event/claim
links before packaging the final SR. Both fictional pairs use event subjects for event
properties. The first now includes context-supported aliases and nested intended spending.
The final audit explicitly guards against lost targets and circular claim/group references.
The subsequent authorized
[five-case translation-only run](../runs/development/20261026-direct-v09-five-case/review.md)
returned four structurally accepted SRs and rejected Bale Bandung for an initial cycle.
Only Sukoharjo was first-pass valid. Source inspection found missing definition content,
incorrect roles and participant links, and a damaging Bondowoso group repair. No test
suite, reconstruction or independent semantic judge was run. The prompt procedure is
implemented, but this run does not demonstrate an overall quality improvement.

## A general translation contract

Direct v0.10 is a small prompt revision after the v0.9 source review. Use a single
direct SPO whenever sufficient; preserve identifying item descriptions in labels while
decomposing expressed relationships. Check argument roles, resolve pronoun arguments
into actual item links, and use event-property predicates when the subject is an event.
Construct event statements before any group that combines them, then add group-level
attribution/grounds outside that group. No new schema, runtime check or correction
policy is introduced. The two existing fictional pairs now also demonstrate simple
carrying and generic conceptual inclusion without additional event structures.
The subsequent authorized [v0.10 five-case run](../runs/development/20261026-direct-v010-five-case/review.md)
returned four structurally accepted SRs and rejected Bale Bandung after correction
created cycles. Only Sukoharjo was first-pass valid. Local participant/role improvements
coexist with damaging reference repairs: Bondowoso substituted unrelated IDs and
Wonosari lost six definition targets to null. Ten calls reported 103,891 tokens.
No tests, reruns, fixes, reconstruction or independent judging were performed.

The translator receives selected content in source order and separately marked context.
It represents stated conclusions and connections without supplying missing premises.
The current input projection includes only passage/context IDs and text; source paths,
selection notes, reviews, and hand-built targets stay outside the model input.

The output is exactly the implemented v0.2 core: shared `objects` and ordered `sections`,
each containing `id`, `heading`, `statements`, and `groups`. `TRANSLATOR_SCHEMA_VERSION`
is `0.2`; loaded demonstrations must match. The request and local model-output check use
the same version. Legacy v0.1 cores remain readable, but are rejected as responses to a
v0.2 translation request.

The template orders the task as complete discussions → shared referents/minimal mention
substitution → smaller meanings with their attachments → connected SPO graph → packaging
and source audit. Qualifications, attribution and stated grounds retain their scope
throughout. These responsibilities share one initial model call; no substituted text,
decomposition tree or process report is emitted or independently inspected.

### The single-call realization

Code projects the packet to selected passage/context IDs and text, prepares the
instructions and optional demonstrations, and requests one complete SR. The model is
instructed to read complete discussions, establish a shared referent dictionary and use
minimal mention substitution internally. For example, context can identify `terdakwa`,
`Ina` and a clearly referring `ia` as one Rina object. This does not authorize rewriting
verbs/connectors or importing context-only findings. Decomposition then retains the
relationships and attachments before choosing direct relations, event properties or
claim references. Each chunk keeps the source's actual section placement.

No Python substitution stage, separate rewrite request or saved intermediate contract
is introduced. The dictionary can grow as decomposition reveals events or other
referents; existing supported identities remain stable. These are prompting instructions,
not deterministic guarantees that the model performed each responsibility correctly.

Splitting repeats within a smaller part when it contains further relationships. It
does not occur mechanically at commas, conjunctions, or line breaks. Qualifications
remain attached to the right action or claim, including actions inside purposes or
reported accounts. Names, aliases, roles, quantities, and supporting details remain
translation content even when they are unnecessary to restate the conclusion.

The final source -> SR review asks where each explicit meaning and connection is
represented. SR -> source asks what wording supports each represented relationship.
This is an instruction to the translator, not an independently executed semantic judge.
Python performs structural validation after the response. Eligible reference correction
can add model calls; reconstruction is also separate. The existing correction contract
and its known target-erasure problem are not changed by this translation revision.

Headings and passage boundaries are different: a section can span slices, or a slice
can contain the end of one discussion and the next heading. Preserve actual headings,
order, and combined elements. If a continuous discussion has no supplied heading, use
a neutral descriptive heading without inventing an Ad number. Sections do not imply AND.

Objects share IDs across sections only when identity is supported. Predicates remain
dynamic Indonesian names; reuse a name for equivalent meaning, direction, and
qualifications rather than introducing synonyms. Distinct meanings remain distinct.
These are model instructions, not deterministic entity resolution or predicate matching.
Use a shared event object when an action needs connected participants or circumstances.
The event is preferably the subject of actor, affected item, origin, destination, time,
permission or price relations, such as `o_movement --dilakukan_oleh--> o_rina`.
Ordinary ownership and simple states can remain direct SPOs; every
verb does not require an event. Fulfilment can be a unary predicate with `null`.

Statement IDs identify claims. Attribution, proof assessment and stated grounds attach
to the relevant claim; an action's circumstances attach to its event. Groups combine
claims, including explicitly stated testimony-supported findings. They contain no bare
person, item, event or evidence IDs. Qualifiers can remain in predicates when scope is clear.

The prompt preserves intention versus completion, negative or modal wording, participant
and item links, quantities, time, attribution, definitions, and stated grounds. It gives
general conventions without prescribing an exact graph or statement count for a sentence.

The final checking instruction asks for valid references and another pass over the source
for omitted or changed meaning. The output contains only JSON, not an explanation of
the model's checking process.

## Demonstrations and provider controls

Few-shot mode supplies two fixed synthetic pairs; zero-shot mode omits the pairs while
retaining the general instructions. Demonstrations teach format and reusable distinctions.
The actual target case's manual representation is not supplied as its answer.

The first pair has two headings and a short identity context. `Terdakwa`, `Ina` and
`ia` resolve to `o_rina`, labeled Rina alias Ina. Actual movement of three books keeps
its origin, destination, time, absent permission and Lilis's instruction connected.
An intended handover retains its unspecified performer and intended recipient. The
later sale, its expected proceeds and the medicine purchase stay in the plan; police
arrest and Damar's report are connected separately. The same books, people and intended
sale are reused across mentions. No completed handover, sale, proceeds or spending
is asserted. This is a fictional example, not a corrected answer to a real packet.

The second pair has two headings inside one passage. Bima and Sari jointly sell a camera
to Nuri for Rp750,000; their compatible accounts support the finding. A later section
contains the court's expressly stated and qualified element conclusion, referencing
the earlier sale statements. It demonstrates one sale with both sellers, a sold item,
buyer and price, plus claim-level attribution and a cross-section grounds reference.
Neither pair supplies a general legal sufficiency rule.

### How development references stay outside the request

`load_examples()` reads only the packaged
`translation/direct/prompt_templates/examples.json` resource. The direct-system
extraction initially relocated this file and `translator.md` without rewriting their
bytes. The subsequent v0.9 revision changes both resources and records new example IDs
and hashes; historical requests retain their original content. Correction and reconstruction
own their compilers and templates under `correction/` and `reconstruction/`. Shared
`prompts/common.py` owns only reusable prompt records, loading and formatting helpers.
The loader does not discover examples in `deprecated/data/examples` or read the corrected five-case drafts,
their manifest, review notes or saved model answers. `translator_input()` independently
projects the current packet to passage/context IDs and text; reference annotations
attached to packet metadata are excluded in both prompt styles.

The demonstrations use fictional people, items and amounts. They teach general patterns
identified during development without supplying the five real cases' answers. Those
five judgments remain development material, not held-out evaluation. Fresh test judgments
must remain outside future prompt and demonstration development.

A court conclusion explicitly present in a selected passage is legitimate translation
input. It is part of the text being represented, rather than a separate reference answer.

Instructions and data are separate API fields. For the current Gemini adapter, instructions
enter `systemInstruction` and data enter a user message. Schema mode requests the local
core schema; explicit JSON mode requests JSON without that schema. The local validator
still checks references and graph constraints afterward.

Temperature defaults to 1.0. The configurable output-token ceiling defaults to 24,576
for staged runs and 8,192 for direct or standalone verbalization; each request records
its actual settings. These are implementation settings, not evidence of optimal translation.
There is no silent output-mode or model fallback. Saved request bytes are the bytes sent.

## Bounded reference correction

Correction runs only when parsed output has exclusively undeclared-reference or invalid
group-member errors. The same translator model receives the selected source, current SR,
ID inventory, editable IDs, allowed addition sections, and fresh validation errors.

Correction v0.7 returns an edit object with five fields: `add_objects`,
`replace_statements`, `replace_groups`, `add_statements`, and `add_groups`. Unused fields
are empty. For example, a missing declaration for a source-supported book can be repaired
with `"add_objects": {"o_book": "buku"}` and four empty arrays. No full SR is requested.

Python derives authority from local validation. Only flagged records may be replaced;
existing IDs and object labels cannot be overwritten. Additions need unused IDs, and
new statements/groups must specify an affected section through `section_id` (`null`
for flat v0.1). All edits are checked before a copy is assembled. Python preserves
unaffected records, positions, sections, and headings, then validates the assembled
graph and checks preservation. This edit contract is independent of the translator's
SR schema and works with both supported formats. Event/claim conventions apply within
the repair boundary; they do not authorize rewriting valid legacy actions.

Each numbered correction folder retains the input, prompt, request, raw edits, parsed
edits, and edit-validation report. Authorized edits also produce an assembled SR,
structural report, and preservation report. A second eligible attempt receives that
assembled SR and freshly computed errors, not the previous edit object. The limit is
two. Malformed edits, unauthorized changes, cycles, and other nonreference failures
stop reconstruction. See [runs/README.md](../runs/README.md) for the file sequence.

This edits references under a restricted contract. It does not establish semantic correctness
or fill omitted meaning. Report initial validity separately from validity after correction.

## Source-free reconstruction and section alignment

The verbalizer receives only a valid semantic core. It resolves references and preserves
qualifications, attribution, combinations, and stated grounds. Its input and request live
under `04_verbalization`; accepted user-facing outputs live under `05_final`.
It has no original source,
translator examples, reviewer notes, or selection metadata.

Version 0.7 reads both formats. For v0.2 it follows represented headings and section
order, keeping distinct unsur discussions in separate paragraphs; one section can
use several paragraphs. Cross-section references retain their actual scope. V0.1
uses only discussion boundaries identifiable from the flat content. The accepted
core enters the request unchanged.

The prompt asks the model to read attribution, intention, negation, conditions and
AND/OR scope before writing assertions. It combines explicit activity properties,
while unconnected activities remain separate sentences. Sharing a person/item or
appearing next to another record does not authorize a temporal or causal connection.
An event label alone does not establish an occurrence. Descriptive labels still
carry content, but unused dictionary entries are not narrated as extra facts.

Use the supplied content words, with only necessary grammar and punctuation; no
synonyms, summaries, legal explanations or repairs. An absent participant stays
absent, without inventing a narrator's claim that it is unknown. Generic activity
labels cannot be expanded from mnemonic IDs. Preserve literal `_unk_`, quantities,
qualifications and content repeated across different sections. The model must not
merge distinct events or append its own diagnosis of incomplete/ambiguous SR.

Five compact fictional examples in the template demonstrate a direct SPO, an
activity with an intended handover, an attributed negative claim, two unconnected
activities and an unspecified activity. They teach interpretation without supplying
any real case's source or corrected answer. They are part of the versioned, hashed
template; no extra call or example-loading mechanism is introduced.

This revision changes instructions and the recorded prompt version only. Accepted
schemas, model configuration, execution and output recording remain unchanged;
empty-label acceptance has not been added. The existing `_unk_` presence check is
mechanical, not a semantic fidelity assessment. No tests, compilation, prompt
execution or model calls accompanied v0.7. Verbalization and judge runs are deferred
until the translation pipeline is ready; these instructions are not measured results.

Five substantive inputs are prepared manually in
[deprecated/data/selection_manifest_substantive.json](../deprecated/data/selection_manifest_substantive.json).
The active baseline uses one joint translation call per judgment and returns the v0.2
section-based core. Translator v0.7 was exercised in the retained 2026-10-20 five-case
run; v0.8 was exercised in the linked seven-case translation-only batch, which retained
substantial meaning errors. The linked v0.9 five-case run also retains source meaning
errors. Preserve original divisions, including
combined elements and within-line boundaries. Automated input
normalization and corpus-level section discovery are deferred.

## What changes after a development run

Compare source → SPO first, then SPO → prose. The
[corrected five-case review](../deprecated/data/examples/reviewed_five_case_v02/review.md) records the
source-linked observations behind this revision. Those drafts remain review references,
not runtime answers or independent gold labels.

Revise the component responsible for the error. A longer prompt is a hypothesis to test,
not proof of better faithfulness. Version changes and new outputs remain separate from
prior evidence. Freeze prompts, demonstrations, settings, and review rules before evaluating
fresh judgments.

Earlier prompt-alignment verification on 2026-10-20 passed 60 tests, with one optional wheel-build
check skipped. The checks cover request boundaries, packaged resources, both core formats,
and bounded repair. Both prompt styles were also compiled for all five actual packets
with reference annotations attached as metadata; the annotations were excluded. These
checks do not measure live translation quality. The separately recorded 2026-10-20 run
and source review provided the preceding model evidence: event links improved in some places,
but omissions, wrong referents, and verbalizer gap filling remain. Wonosari's correction
also changed an unaffected record into a self-reference and was rejected. That
historical corrector returned a complete core. Correction v0.7 now uses restricted edits,
with focused offline checks including rejection of the observed Wonosari `s22` rewrite.
The subsequent [restricted-edit batch](../runs/development/20261020-restricted-edits-v07/review.md)
completed all five cases with four accepted repairs. Bondowoso's 17 edited targets and
Sidoarjo's three edited targets became `null`, losing explicit content while passing
scope and reference checks. The next repair-quality discussion must address this loss;
the live batch does not establish an overall semantic-quality improvement.

The design draws on the paper's staged extraction and structured intermediate representation.
Provider documentation describes the request interface; the judicial-text conventions
are this project's adaptation. See the [Gemini structured-output documentation](https://ai.google.dev/gemini-api/docs/structured-output)
and [generateContent reference](https://ai.google.dev/api/generate-content) for the external API.
