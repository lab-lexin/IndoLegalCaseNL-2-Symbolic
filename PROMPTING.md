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
| [Translator](spo_legal/prompt_templates/translator.md) | Joint v0.2 translation, shared objects/predicates, section assignment, and preservation conventions | 0.6 |
| [Synthetic examples](spo_legal/prompt_templates/examples.json) | Two fixed fictional section-based input/output demonstrations | Shared objects/intention/timing and cross-section conclusion/grounds |
| [Reference correction](spo_legal/prompt_templates/reference_correction.md) | Standalone targeted repair from current output, declared IDs, and fresh errors; preserve v0.1/v0.2 format | 0.5 |
| [Verbalizer](spo_legal/prompt_templates/verbalizer.md) | Read the accepted v0.1/v0.2 core and reconstruct its meaning | 0.4 |

Templates are package resources, not an explanatory copy. `spo_legal/prompts.py` loads
their actual text and records versions and hashes. The retained five-case baseline used
translator 0.4 and verbalizer 0.2; the current revision has no new live evaluation yet.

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

The template orders the task as section identification → shared objects and reusable
relations → linked claims/details → qualifications → combinations and stated grounds.
Its final audit checks structure, global references, reuse, and source coverage.
Instructions are one model call, not separately executed extraction stages.

Headings and passage boundaries are different: a section can span slices, or a slice
can contain the end of one discussion and the next heading. Preserve actual headings,
order, and combined elements. If a continuous discussion has no supplied heading, use
a neutral descriptive heading without inventing an Ad number. Sections do not imply AND.

Objects share IDs across sections only when identity is supported. Predicates remain
dynamic Indonesian names; reuse a name for equivalent meaning, direction, and
qualifications rather than introducing synonyms. Distinct meanings remain distinct.
These are model instructions, not deterministic entity resolution or predicate matching.
Unary statements, statement references, and AND/OR combinations retain their existing
semantics. Qualifications may remain in predicates when scope is clear. Fulfilment can
be a direct predicate with `null`, without a status object.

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

The first pair has two explicit source headings: taking three books, then intending
to sell those same books and their non-sale at arrest. It demonstrates shared Rina/book
IDs, quantity, section assignment, and intention versus completion. The second pair has
two headings inside one passage: movement of a box, then the court's attributed element
conclusion based on that movement. Its grounds group references earlier statements
without including the conclusion. Neither pair supplies a reusable legal sufficiency rule.

Instructions and data are separate API fields. For the current Gemini adapter, instructions
enter `systemInstruction` and data enter a user message. Schema mode requests the local
core schema; explicit JSON mode requests JSON without that schema. The local validator
still checks references and graph constraints afterward.

Temperature defaults to 1.0, the output-token limit is 8,192, and each request records
its actual settings. These are implementation settings, not evidence of optimal translation.
There is no silent output-mode or model fallback. Saved request bytes are the bytes sent.

## Bounded reference correction

Correction runs only when parsed output has exclusively undeclared-reference or invalid
group-member errors. The same translator receives selected source, the current raw
response, the ID inventory, editable record IDs, and fresh validation errors.

Python checks that existing IDs/labels survive and unaffected statements/groups remain
unchanged. For v0.2 it also preserves section IDs, headings, order, and every existing
record's section membership. The compiler inventories records across all sections and
requests the same format as the current attempt. Both formats use the self-contained
correction contract, so a legacy repair cannot inherit the active v0.2 translation contract.
Correction v0.5 changes that compiler composition; its Markdown resource remains unchanged.
Each attempt has separate prompt, request, response, validation, and preservation
artifacts. A second eligible correction sees the latest output; the limit is two.
Each attempt has a numbered folder under `03_corrections`; its `input.json` records
the source, prior response, and feedback separately from that attempt's result.
Malformed output, other structural errors, or a preservation violation stop reconstruction.

This edits references under a restricted contract. It does not establish semantic correctness
or fill omitted meaning. Report initial validity separately from validity after correction.

## Source-free reconstruction and section alignment

The verbalizer receives only a valid semantic core. It resolves references and preserves
qualifications, attribution, combinations, and stated grounds. Its input and request live
under `04_verbalization`; accepted user-facing outputs live under `05_final`.
It has no original source,
translator examples, reviewer notes, or selection metadata.

Version 0.4 reads both formats. For v0.2 it follows represented section order and gives
each section its own paragraph, preserving combined elements and resolving cross-section
references. The accepted core enters the request unchanged. V0.1 retains the earlier
instructions for distinct discussions identifiable from flat represented content.

Five substantive inputs are prepared manually in
[data/selection_manifest_substantive.json](data/selection_manifest_substantive.json).
The active baseline uses one joint translation call per judgment and returns the v0.2
section-based core. Prompt/demonstration alignment is implemented; aligned-pipeline offline
verification and a five-case model run remain separately approved items. Preserve original
divisions, including combined elements and within-line boundaries. Automated input
normalization and corpus-level section discovery are deferred.

## What changes after a development run

Compare source → SPO first, then SPO → prose. Use the [retained review](runs/development/20261008-five-case-baseline/review.md)
as development evidence: conditional/temporal links, action-item links, attribution,
definition decomposition, and stated grounds need attention.

Revise the component responsible for the error. A longer prompt is a hypothesis to test,
not proof of better faithfulness. Version changes and new outputs remain separate from
prior evidence. Freeze prompts, demonstrations, settings, and review rules before evaluating
fresh judgments.

The design draws on the paper's staged extraction and structured intermediate representation.
Provider documentation describes the request interface; the judicial-text conventions
are this project's adaptation. See the [Gemini structured-output documentation](https://ai.google.dev/gemini-api/docs/structured-output)
and [generateContent reference](https://ai.google.dev/api/generate-content) for the external API.
