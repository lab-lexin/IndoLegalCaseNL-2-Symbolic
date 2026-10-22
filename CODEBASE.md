# Follow one run through the code

The runtime is a small standard-library Python package. Its path is prepared packet →
translator → structural validation → eligible reference repair → accepted semantic core →
source-free verbalizer → saved reconstruction → researcher review.

## Responsibilities

| Module | Responsibility |
| --- | --- |
| [__main__.py](spo_legal/__main__.py) | Parse CLI options and return a success/failure code |
| [packets.py](spo_legal/packets.py) | Verify source hashes, exact slices, and manifest consistency |
| [prompts.py](spo_legal/prompts.py) | Prepare permitted inputs and load/compile packaged instructions |
| [schema.py](spo_legal/schema.py) | Parse JSON, check the core and dependencies, and provide a generation schema |
| [corrections.py](spo_legal/corrections.py) | Define permitted repair operations, check edit authority, and assemble a copy of the SR |
| [gemini.py](spo_legal/gemini.py) | Resolve configuration, build requests, and perform bounded HTTP attempts |
| [network.py](spo_legal/network.py) | Classify errors using safe categories and static guidance |
| [usage.py](spo_legal/usage.py) | Aggregate recorded provider counters and identify incomplete usage reporting |
| [pipeline.py](spo_legal/pipeline.py) | Coordinate stages and retain each input, output, check, and failure |
| [artifacts.py](spo_legal/artifacts.py) | Map stages to fixed output paths deterministically |
| [run_batch.py](scripts/run_batch.py) | Verify a manifest and run it in a new explicit batch directory |

## Prepare and verify input

`check_packet()` reads the declared local XML snapshot and compares its byte hash and
exact 1-based line / 0-based half-open Unicode character slices. `check_manifest()` also
checks packet identities and selection metadata. It performs no source normalization,
PDF verification, or automatic judicial-section discovery.

`run` consumes a prepared packet; `check-packets` is a separate operation. The batch
runner performs packet checks before model calls. The included sources live in
`data/sources/`, so the checkout needs no sibling corpus folder.

## Compile the translator request

The CLI has three model operations: `translate` saves SR only, `run` translates and
reconstructs, and `verbalize` reconstructs a supplied SR. `execute(translation_only=True)`
uses the ordinary translation/validation/repair path and stops after saving accepted
final SR/validation files. It cannot be combined with `verbalize_only=True`.

`translator_input()` selects only passage/context IDs and text. `compile_translator()`
loads the Markdown template and, in few-shot mode, two fixed synthetic pairs.
`CompiledPrompt` stores separate instructions and user data with versions and hashes.
`readable()` is a combined inspection view rather than the API request body.
Its `schema_version` identifies the SR format; correction additionally supplies its own
`response_schema` and `response_contract`. The active translator
uses v0.2 with matching section-based instructions and examples. The prompt version is
0.8; fixed demonstration IDs and hashes distinguish revised examples from historical runs.
Only the packaged fictional pairs are loaded. Corrected development drafts and review
metadata are not discovered or injected as answers. The same compiler handles event
objects and claim references through the existing schema; no extra extraction call is added.

V0.8 adds an explicit meaning-decomposition responsibility before referent assignment
and SPO construction. The model reads each complete element discussion, separates
relationships with their scope intact, and reviews source -> SR and SR -> source.
Only the resulting SR is returned. The first fictional pair also includes a movement's
intended handover; the joint-sale pair remains the second demonstration. This revision
was initially inspected without execution, then exercised by the authorized
[seven-case translation-only batch](runs/development/20261022-seven-case-translation-v08/review.md).
All cases completed structurally and usage was recorded; source review found meaning
errors. No automated tests were run.

In `execute()`, `save_prompt()` saves the exact role text and constructs a credential-free
request. `build_request()` supplies instruction/data roles and output configuration;
`encode_request()` supplies identical bytes for artifact storage and transport.

## Execute and retain the response

`completion()` lazily loads explicit settings when a model stage is entered. CLI model
overrides take precedence over stage env values and the shared model setting. Credentials
enter only the HTTP header and are excluded from artifacts and diagnostics.
Translation-only configuration disables verbalizer model loading, including validation
of an unused verbalizer name; the translator remains required. The normal full run
continues to require both models.

`Gemini.complete()` uses the selected model, request, and route for at most two transient
HTTP attempts. Permanent conditions stop. It collects visible text, finish reason,
returned model version, numeric usage, and attempt information. Empty, malformed, and
incomplete responses fail explicitly. `classify_transport()` uses known exception types
and numeric codes without copying credential-bearing exception strings.

## Validate and optionally repair references

`checked_representation()` saves the raw/parsed attempt and structural report. `validate()`
checks exact fields, ID uniqueness, target types, references, logical groups, and cycles
for flat v0.1 or section-based v0.2. V0.2 section IDs/headings must be nonempty, and section
IDs must be distinct. Object/statement/group references resolve across the whole judgment;
section IDs are not content references. Model outputs must match the request's schema
version. It does not assess source meaning.

`reference_only()` limits correction to undeclared references and invalid group members.
`compile_reference_correction()` supplies the current SR, selected source, declared IDs,
section membership, editable IDs, allowed addition sections, and fresh validation errors.
Correction v0.7 requests `reference_edits_v1`, rather than another complete core.

The model proposes additions and replacements. `apply_reference_edits()` independently
checks the current errors, then accepts replacements only for flagged records. New objects
cannot overwrite existing IDs/labels; new statements/groups need globally unused IDs
and must belong to a section containing a flagged record. For flat v0.1 additions,
`section_id` is `null`. Unknown operations, deletions, renaming, moving records, and
duplicate replacements are rejected before assembly.

Only after all edits pass does Python copy the current SR, replace authorized records
in place, and append additions. Unaffected content stays as it was. `validate()` checks
references and cycles on the assembled SR. `correction_preservation()` remains a separate
defensive check for IDs, labels, headings, section order, membership, and unaffected records.
The edit format is separate from the SR format; both v0.1 and v0.2 are supported.

Each attempt is saved under `03_corrections/01/`, `02/`, and so on. `input.json` captures
the selected source, previous assembled representation, and feedback. `response.txt`
retains raw proposed edits; `edits.json` and `edits_validation.json` record parsed edits
and scope/shape checks. When those checks pass, `representation.json`, `validation.json`,
and `preservation.json` record the assembled candidate and its checks. Rejected edits
produce no candidate. A second attempt sees the latest assembled SR and fresh reference
errors, never the preceding edit response. The limit stays two.

Malformed edits, scope violations, cycles, and other nonreference failures stop before
verbalization. Source support and semantic necessity of additions remain review questions.
`run.json` records edit validity separately from candidate validity and identifies the
accepted core. HTTP retries remain separate from correction calls.

## Reconstruct the accepted core

`semantic_core()` accepts an exact valid v0.1 or v0.2 core and returns a deep copy without
flattening sections. `core_sections()` and `core_records()` provide technical traversal
without rewriting the serialized core.
`verbalizer_input()` exposes that core alone. `compile_verbalizer()` loads its separate
instructions; `completion()` saves the raw prose in `04_verbalization/response.txt`
and the completed reconstruction in `05_final/reconstruction.txt`.

The accepted attempt stays in its original stage folder. `05_final/representation.json`
and `05_final/validation.json` are byte copies of that accepted core and its validation,
rather than the initial invalid attempt. If verbalization fails, the accepted core stays
available while no final reconstruction is produced.

`verbalize` skips translation for a supplied core. The fixture provider skips credentials
and HTTP, using supplied data plus `fixture_rendering()` for deterministic diagnostic notation.
Translation-only fixture runs retain and validate the supplied core without rendering it.

`run.json.mode` distinguishes `translate_only`, `translate_then_verbalize`, and `verbalize`.
`reconstruction_outcome` is `not_requested`, `not_started`, `incomplete`, or `completed`.
Run status describes completion of the requested operation; a completed translation-only
run therefore has a saved SR and no reconstruction.

V0.2 verbalizer input retains section headings, order, membership, and shared objects.
The fixture renderer prints each section's heading and records in order. This is a
deterministic technical rendering, not natural-language reconstruction. See
[SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md) for the representation contract.

## Read completion and verify changes

`RunResult` exposes status, output directory, exit code, failure category/hint, and
translation outcome and usage. Handled failures retain available artifacts and add `failure.json`.
`artifact_layout_version` is 2. Each run includes `review.md` beside
`run.json`, with separate `01_inputs`, `02_translation`, `03_corrections`,
`04_verbalization`, and `05_final` folders as applicable. Paths in metadata are relative
to the run directory. New CLI runs default to `runs/development`; batch outputs are organized by packet under
an explicitly named experiment. No per-run README is generated; see the single
[runs/README.md](runs/README.md) for artifact order.
`run.json.schema_version` records the detected representation format rather than a
hard-coded v0.1. Unparsed JSON has no detected version; stage prompt metadata separately
records the generation contract. Batch case summaries include the detected version.

At completion or handled failure, `summarize_usage()` reads each recorded stage's provider
metadata. Failed model stages may keep usage under `completion_metadata`; fixture stages
have zero model usage. `combine_usage()` aggregates case reports for the batch. Reports
live inside existing `run.json` and `summary.json` files, and the CLI includes the run report.

`model_calls` counts model-stage invocations; `request_attempts` counts their HTTP attempts,
including retries. Stage names keep reference corrections separate from translation and
verbalization. `reported_tokens` sums the available input/output/cache/thinking/total
counters. Cached input is a subset of input; optional counters are not added to totals.
Missing counters stay `null` when none are reported. Partial sums are marked through
`usage_complete: false`; `unreported_attempts` counts attempts lacking returned counters.
If attempt counts are unavailable, they stay `null`. Completeness requires input, output,
and provider total for every attempt; optional cache/thinking counts can still be unknown.
These reports do not infer billed usage for transport failures or estimate currency cost.

The batch runner accepts `--translation-only`, retains each case's mode and reconstruction
outcome, and updates aggregate usage after every case, including failures. Its default
still performs full round trips. Existing run artifacts are not rewritten by this change.

The existing offline suite covers malformed graphs, boundaries, request bytes/hashes,
resource packaging, provider failures, source slices, and bounded corrections. Optional
wheel building requires local build dependencies; ZIP resource loading is checked independently.

Review source, core, and prose independently after a model run. A valid graph or completed
pipeline is execution evidence; meaning preservation still needs source-conditioned review.
