# How translation instructions become a run

Read [SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md) for the general target.
This document explains the implemented prompting mechanism and what remains to align
with element-section organization.

```text
Prepared passage IDs/text + marked context
     + general instructions + optional fixed demonstrations
                         ↓
                objects/statements/groups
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
| [Translator](spo_legal/prompt_templates/translator.md) | Task boundary, output contract, general decomposition and preservation conventions | 0.5 |
| [Synthetic examples](spo_legal/prompt_templates/examples.json) | Two fixed fictional input/output demonstrations | One intention/timing example and one unary-conclusion/grounds example |
| [Reference correction](spo_legal/prompt_templates/reference_correction.md) | Targeted edits from current output, declared IDs, and fresh errors; preserve v0.1/v0.2 format | 0.4 |
| [Verbalizer](spo_legal/prompt_templates/verbalizer.md) | Read the accepted v0.1/v0.2 core and reconstruct its meaning | 0.4 |

Templates are package resources, not an explanatory copy. `spo_legal/prompts.py` loads
their actual text and records versions and hashes. The retained five-case baseline used
translator 0.4 and verbalizer 0.2; the current revision has no new live evaluation yet.

## A general translation contract

The translator receives selected content in source order and separately marked context.
It represents stated conclusions and connections without supplying missing premises.
The current input projection includes only passage/context IDs and text; source paths,
selection notes, reviews, and hand-built targets stay outside the model input.

The output is exactly the implemented v0.1 core. Instructions explain identity reuse,
dynamic predicates, unary statements, statement references, and explicit AND/OR combinations.
Qualifications may remain in predicates when scope is clear. Fulfilment is shown directly
as a predicate with `null`, rather than requiring a status object.
V0.2 is implemented for technical readers, but `TRANSLATOR_SCHEMA_VERSION` remains
`0.1` until the translator template and demonstrations are aligned in the next approved
item. Loaded demonstrations must match that active version. The request and local
model-output check use the same version; there is no implicit format switch.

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
requests the same format as the current attempt. V0.2 repair uses its self-contained
correction contract rather than appending the active v0.1 translator output instructions.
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
The next baseline will use one joint translation call per judgment and return shared
`objects` with ordered `sections`, each containing `id`, `heading`, `statements`, and `groups`.
The v0.2 schema and technical readers are ready. The active translator prompt and
demonstrations still require the flat core; their alignment and activation are the next
separately approved item. Preserve original divisions, including combined elements and
within-line boundaries. Automated input normalization and section discovery are deferred.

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
