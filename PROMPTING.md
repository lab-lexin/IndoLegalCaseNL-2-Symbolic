# How translation instructions become a run

Read [SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md) for the general target.
This document explains the implemented prompting mechanism, section organization,
and the boundary between instructions and evaluated model behavior.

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
| [Translator](spo_legal/translation/direct/prompt_templates/translator.md) | Joint v0.2 translation with chunk-first meaning decomposition, connected SPOs, and source review in both directions | 0.8 |
| [Synthetic examples](spo_legal/translation/direct/prompt_templates/examples.json) | Two fixed fictional input/output demonstrations | Book movement/intended handover/sale intention and joint camera sale/evidence/conclusion |
| [Reference correction](spo_legal/correction/prompt_templates/reference_correction.md) | Proposed edits for flagged records and necessary additions; Python checks scope and assembles the SR | 0.7 |
| [Verbalizer](spo_legal/reconstruction/prompt_templates/verbalizer.md) | Follow event and claim links in the accepted core; preserve unknown participants and source scope | 0.5 |

Templates are package resources, not an explanatory copy. Each component's `prompts.py` loads
their actual text and records versions and hashes. The 2026-10-14 development batch
used translator 0.6, correction 0.5 and verbalizer 0.4. The
[2026-10-20 development run](runs/development/20261020-five-case-events-v07/review.md)
used translator 0.7, correction 0.6 and verbalizer 0.5: four cases completed and one
failed correction validation. Source review still found meaning errors. Correction 0.7
also completed a [five-case live batch](runs/development/20261020-restricted-edits-v07/review.md).
All five completed structurally; repairs still erased meaningful arguments in two cases.
The SR schema remains v0.2.

Translator v0.8 is the first realization of
[TRANSLATION_PIPELINE_DESIGN.md](TRANSLATION_PIPELINE_DESIGN.md). It adds an explicit
decomposition step and extends the book example with a purpose-linked handover. The
camera example remains the second pair. After source inspection, the authorized
[seven-case translation-only batch](runs/development/20261022-seven-case-translation-v08/review.md)
exercised this revision. All cases completed structurally; source review found meaning
errors, destructive corrections, and broad omissions in Sleman. No automated tests or
independent semantic judging were run.

## A general translation contract

The translator receives selected content in source order and separately marked context.
It represents stated conclusions and connections without supplying missing premises.
The current input projection includes only passage/context IDs and text; source paths,
selection notes, reviews, and hand-built targets stay outside the model input.

The output is exactly the implemented v0.2 core: shared `objects` and ordered `sections`,
each containing `id`, `heading`, `statements`, and `groups`. `TRANSLATOR_SCHEMA_VERSION`
is `0.2`; loaded demonstrations must match. The request and local model-output check use
the same version. Legacy v0.1 cores remain readable, but are rejected as responses to a
v0.2 translation request.

The template orders the task as section identification → smaller meanings with their
connections → shared objects and reusable relations → meaningful SPOs and event/claim
links → qualifications → stated grounds. Its final audit checks structure, global
references, reuse, and source coverage in both directions. These responsibilities
share one initial model call; no intermediate decomposition or process report is emitted.

### The single-call realization

Code projects the packet to selected passage/context IDs and text, prepares the
instructions and optional demonstrations, and requests one complete SR. The model
reads complete element discussions as working chunks, separates each expressed
relationship while retaining what it describes, then applies the direct-relation,
event-object, and claim-reference conventions. Chunks can share referents and explicit
grounds; each keeps the source's actual section placement.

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
The event can receive actor, affected item, origin, destination, time, permission or
price relations. Ordinary ownership and simple states can remain direct SPOs; every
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

The first pair has two headings: Rina moves three books from a cupboard to a desk without
Damar's permission, for an intended handover to a buyer, then intends to sell the same
books but has not sold them at arrest. It connects the movement's item, origin,
destination, time and permission, preserves entire ownership, and links its purpose
to an intended handover of the same books to an unnamed intended recipient. It asserts
neither a completed handover nor a completed sale, and supplies no handover performer
that the passive source wording leaves unstated.

The second pair has two headings inside one passage. Bima and Sari jointly sell a camera
to Nuri for Rp750,000; their compatible accounts support the finding. A later section
contains the court's expressly stated and qualified element conclusion, referencing
the earlier sale statements. It demonstrates one sale with both sellers, a sold item,
buyer and price, plus claim-level attribution and a cross-section grounds reference.
Neither pair supplies a general legal sufficiency rule.

### How development references stay outside the request

`load_examples()` reads only the packaged
`translation/direct/prompt_templates/examples.json` resource. The direct-system
extraction relocated this file and `translator.md` without rewriting their bytes;
prompt versions and demonstration content remain unchanged. Correction and reconstruction
own their compilers and templates under `correction/` and `reconstruction/`. Shared
`prompts/common.py` owns only reusable prompt records, loading and formatting helpers.
The loader does not discover examples in `data/examples` or read the corrected five-case drafts,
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

Temperature defaults to 1.0, the output-token limit is 8,192, and each request records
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
stop reconstruction. See [runs/README.md](runs/README.md) for the file sequence.

This edits references under a restricted contract. It does not establish semantic correctness
or fill omitted meaning. Report initial validity separately from validity after correction.

## Source-free reconstruction and section alignment

The verbalizer receives only a valid semantic core. It resolves references and preserves
qualifications, attribution, combinations, and stated grounds. Its input and request live
under `04_verbalization`; accepted user-facing outputs live under `05_final`.
It has no original source,
translator examples, reviewer notes, or selection metadata.

Version 0.5 reads both formats. For v0.2 it follows represented section order and gives
each section its own paragraph, preserving combined elements and resolving cross-section
references. The accepted core enters the request unchanged. V0.1 retains the earlier
instructions for distinct discussions identifiable from flat represented content.

The verbalizer follows event participants and reconstructs their combined meaning as
ordinary prose. It retains intended or reported status and does not treat an event label
alone as an occurrence. If the sold item is unlinked, it stays unspecified; a nearby
phone label is not sufficient to supply that missing participant. Previously saved
statement-based action links remain readable without completing their missing content.

Five substantive inputs are prepared manually in
[data/selection_manifest_substantive.json](data/selection_manifest_substantive.json).
The active baseline uses one joint translation call per judgment and returns the v0.2
section-based core. Translator v0.7 was exercised in the retained 2026-10-20 five-case
run; v0.8 was exercised in the linked seven-case translation-only batch, which retained
substantial meaning errors. Preserve original divisions, including
combined elements and within-line boundaries. Automated input
normalization and corpus-level section discovery are deferred.

## What changes after a development run

Compare source → SPO first, then SPO → prose. The
[corrected five-case review](data/examples/reviewed_five_case_v02/review.md) records the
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
The subsequent [restricted-edit batch](runs/development/20261020-restricted-edits-v07/review.md)
completed all five cases with four accepted repairs. Bondowoso's 17 edited targets and
Sidoarjo's three edited targets became `null`, losing explicit content while passing
scope and reference checks. The next repair-quality discussion must address this loss;
the live batch does not establish an overall semantic-quality improvement.

The design draws on the paper's staged extraction and structured intermediate representation.
Provider documentation describes the request interface; the judicial-text conventions
are this project's adaptation. See the [Gemini structured-output documentation](https://ai.google.dev/gemini-api/docs/structured-output)
and [generateContent reference](https://ai.google.dev/api/generate-content) for the external API.
