# Follow one run through the code

The boundary is **prepared packet -> translation -> SR checks -> optional
reconstruction -> optional judging**. Translation represents explicit source
meaning; none of these workflow components performs legal inference.

## Responsibilities

| Area | Responsibility |
| --- | --- |
| `packets.py` | Validate source packets and their recorded source slices |
| `translation/shared/prepared.py` | Select prepared analyses and derive fixed element sections |
| `execution/configuration.py` | Resolve translation experiment settings and runtimes |
| `execution/experiment.py` | Dispatch the configured operation |
| `execution/runners/` | Execute workflows; see the runner table below |
| `execution/progress/` | Observe saved state, render progress and estimate remaining time |
| `execution/reports/` | Build case rows and normalized usage totals |
| `models/` | Prepare/submit recorded requests through provider adapters |
| `artifacts/` | Record files and metadata at deterministic paths |
| `translation/checks/` | Inspect source links, tree shape, preservation and continuation policy |
| `translation/compiler.py` | Serialize explicit tree edges and operators into SPOs/groups |
| `translation/assembly.py` | Collect records into the fixed final sections |
| `representation/schema.py` | Parse and structurally validate the final SR |
| `correction/`, `reconstruction/`, `evaluation/` | Own their procedures, contracts and prompts |
| `serving/` | Download models and supervise servers independently of experiments |

Shared low-level files stay at the package root: `storage.py` handles safe
filesystem writes and Windows paths; `config_values.py` checks primitive config
values. `errors.py` and `diagnostics.py` hold error categories and user hints.
Data preparation still uses the small public prepared-input/validation entry
points; its files and frozen runtimes were not migrated.

OpenRouter and chat_endpoint use the same bounded worker pool. Lazy client setup
is locked and HTTP handlers/stream state belong to each request. Each worker owns
one case recorder, while the coordinator owns aggregate batch writes. Gemini stays
serial. Concurrency limits active cases/requests, not simultaneous stages within a
case. The SFT teacher configs select four; provider throughput has not been measured.
Ctrl-C stops dispatch and drains active cases through their remaining stages.

## Which execution file to read

| File in `execution/` | Read it for |
| --- | --- |
| `experiment.py` | Entry through `scripts/run_experiment.py` |
| `runners/batch.py` | Manifest selection, case scheduling and batch stop/continue policy |
| `runners/case.py` | One packet/SR: load or translate, accept or retain candidate, optional downstream work |
| `runners/reconstruction.py` | Configured reconstruction from saved SRs |
| `runners/evaluation.py` | Standalone judging and shared judge integration |
| `runners/continuation.py` | Attach reconstruction/judging to original terminal run folders |
| `resume.py` | Claim one batch, fingerprint its setup and recover unfinished cases |
| `models/checkpoints.py` | Commit complete responses and replay them without another call |
| `runners/comparison.py` | Launch configured method comparisons |
| `runners/plan.py`, `plan_config.py` | Check explicit model groups, run their experiments, and stop owned servers before changing models |
| `scheduling.py` | Shared bounded case scheduling and supported concurrent providers |
| `results.py` | Case/batch result types, without runner dependencies |
| `progress/display.py` | CLI rendering and watch lifecycle |
| `progress/snapshot.py` | Read current batch/case/stage state |
| `progress/estimates.py` | ETA from comparable saved evidence |
| `reports/cases.py`, `reports/usage.py` | Summary fields and token/call aggregates |

The single-case runner has three named operations:
`_load_case_input`, `_accept_representation`, `_run_downstream`.
Its `execute` function retains setup, status/failure handling and finalization.
Recorded calls belong to `models/calls.py`; recording belongs to
`artifacts/recorder.py`, not to individual workflow runners.

SFT dataset creation uses scripts/prepare_sft_dataset_creation.py to materialize
standard experiment configs and selection CSVs from a pinned plan. It does not
implement another runner or submit calls. Each config reuses experiment.py and the
existing batch/case path; output_root places its artifacts under data/sft/.
See [the batch guide](../configs/experiments/sft-dataset-creation/README.md).

## Prepare and verify input

`packets.py` checks the packet's source contract. The prepared-input projection
then fixes article/element membership, headings and passage order. Ad 1 is included
when prepared; context outside those reasoning sections is not sent to translation.

For example, a source slice claiming offsets for `rumah Budi` must equal those
exact characters. The check verifies the slice, not whether Budi owns the house.

## Single-call translation ownership

Both direct variants live in `translation/direct/`:

| File | Purpose |
| --- | --- |
| `system.py` | One model call returning final SR |
| `compiled.py` | One model call returning complete labels plus trees |
| `compile_response.py` | Validate/adapt the labeled-tree response to the common compiler |
| `prompts.py` | Shared decisions with an explicit SR or tree response contract |
| `prompt_templates/` | Shared instructions, two contracts and separate SR/tree example banks |

Registry values remain `direct`, `direct_compiled` and `staged`; only package
ownership changed. Direct final-SR generation checks section identity/order and
final SR structure. Direct compiled additionally checks tree shape and tree-to-SR
retention. It requests no source excerpts, so `source_spans_checked:false` is
explicit; source coverage is not claimed.

The shared `prompts/examples.py` loads and displays grouped demonstrations,
validates their envelope/unique IDs and records both file and example hashes.
Principle/guidance text is part of the example hash. Direct's loader additionally
checks its endpoint's SR/tree contract. Groups guide demonstrations; they introduce
no new SR fields or claimed semantic validation. See the prompt guide's example map.

## Staged inputs, outputs and checks

`translation/staged/system.py` controls call order and recording.
`prompts.py` compiles each request; `contracts.py` owns response schemas;
`stages.py` has one named consumer per response. Staged 0.26 keeps five calls and
SR v0.2. Each stage reads its own
`examples_<stage>.json` with complete input/output pairs grouped by principle.
It does not execute preceding handoffs to construct demonstration inputs.

| Call | Input -> output | Mechanical checks |
| --- | --- | --- |
| Entities | Fixed element passages -> entity ID/label dictionary | Dictionary shape, readable unique IDs, nonblank labels |
| References | Passages + entity dictionary -> minimally rewritten passages | Same passage IDs/order, newline and literal `_unk_` retention; text-change diff retained for inspection |
| Division | Resolved element text -> ordered description units with source fragments | Fixed sections, unique roots, exact source links, order, actual interval overlap, text/marker coverage |
| Unpacking | Full resolved element + descriptions + referents -> property trees | Required roots, ID/edge/target shape, AND/OR structure, same-section content refs and no reference cycles |
| Pending labels | Existing referents + trees + pending IDs -> missing labels | Existing IDs not redeclared; returned labels match the pending set |

Examples of what these checks mean:

- **References:** changing `belum menjual` to `menjual` appears in the saved
  rewrite diff, but does not fail a reference-only check: no such semantic check
  is implemented. Removing `_unk_` does fail the count guard. The selected
  antecedent and whether edits are only reference substitutions require review.
- **Division:** `black berry` cannot locate source `black_berry`. In observation,
  its link remains unresolved with null offsets; the description may still be
  unpacked using the supplied full element text.
- **Source overlap:** ranges `[0, 10)` and `[8, 15)` overlap. Disjoint ranges
  listed in reverse order fail order only, not overlap. Exact string matching
  resolves quotes/occurrences; interval comparisons check positions afterward.
- **Tree structure:** `["mengambil", "kamera"]` is an edge pair. A missing edge
  target field, unknown content root or content-reference cycle blocks consumption.
  A structurally permitted null target is not rejected by a connector word list.
- **Pending labels:** using `ev_penjualan_kamera` without an existing label creates
  a pending ID. A missing returned label remains an error; code does not invent it.

Source alignment is audited **once at division**, in `checks/source.py`.
Unpacking reuses that audit; encoding checks preservation of its new tree input
rather than searching the source again. Source audit describes division's citations,
not semantic equivalence of later generated content.

## Compilation and final SR checks

The last staged call supplies labels. `compiler.py` deterministically turns each
represented tree edge into an SPO, builds explicit AND/OR groups and declares
explicit `{"value": "..."}` literals. No model interprets the source here.
`assembly.py` places these records in their fixed sections.

`checks/preservation.py` checks that the compiler retains the supplied tree's
edges, targets and alternatives. For example, an OR branch containing two
properties stays one bundled alternative. This checks conversion fidelity to
the tree; a mistaken tree can still pass.

`representation/schema.py` checks the final dictionary/sections, exact record
fields, ID uniqueness, declarations, reference/group integrity and supported values.
For example, an SPO referring to `kamera` without a declared object or record ID
fails `undeclared_reference`; an existing ID with the wrong real-world meaning
cannot be detected by that check. Literal `_unk_` guards check referenced-content
presence, not complete unknown-token meaning or coverage.

## Observation continuation through source-audit failures

`checks/structure.py` makes the decision visible where the check runs:

- `require(...)` rejects structure needed to consume the next input.
- `audit_check(...)` raises in strict mode; in observation it records an error
  when the caller has a usable continuation path.
- Source-location failures retain unresolved links. Coordinate-dependent checks
  report `not_checked` with a reason instead of fabricated positions.

`checks/policy.py` holds a per-handoff `ValidationAudit` using `ContextVar`,
so concurrent cases do not share errors. There is no hidden error-name allowlist.
Malformed JSON, missing roots/required fields, identity conflicts and cycles still
block dependent consumers. Batch stopping is a separate setting.

Continued errors remain in stage reports and final `candidate_validation.json`.
An error-bearing final core is `candidate.json`, not accepted
`representation.json`; reconstruction/judging do not run on it.
No deterministic check certifies qualifier meaning, temporal direction, connector
attachment, antecedent selection or complete source faithfulness.

## Reconstruct and judge

The case runner calls `reconstruction/procedure.py` with the accepted SR only.
The verbalizer input contains shared object labels and ordered reasoning blocks;
organizational headings/source passages are excluded. Its checks do not repair SR.
`reconstruction/schema.py` validates ordered element IDs and sentence arrays. Code
assigns sentence IDs and saves reconstruction.json alongside readable prose; the
model's sentence segmentation and semantic fidelity are not proven by this check.

`evaluation/configuration.py` selects backend `llm` (default) or `jev`.
`evaluation/inputs.py` reuses prepared source membership
and aligns reconstruction by exact element IDs. `evaluation/procedure.py` makes one
call per case containing all element passage/sentence inventories. One response
contains ordered element results. `evaluation/llm/` owns generative prompts,
configuration, backend and contracts; `llm/legacy_schema.py` retains the older
parser. `evaluation/jev/questions.py` builds native Choice questions from existing
units; `jev/contracts.py` checks question coverage and probability/choice shape.
`jev/backend.py` records and normalizes the native answers. Jev records null reasons,
probabilities and confidence; LLM retains written reasons. Shared `results.py`
derives identical counts/rollups. Neither backend has duplicate findings lists.
Aggregation lives in `evaluation/aggregation.py`, with separate case/element/unit
counts. No numeric partial weight is assigned. These checks cannot establish the
semantic truth of the explanations. See [the current execution contract](EVALUATION_EXECUTION.md).

`models/adapters/openrouter/decisions.py` owns the non-streaming Decisions HTTP
protocol. It reuses connection/environment/retry/storage utilities while the
existing OpenRouter chat runtime remains dedicated to completions. No chat sampling
or output-token controls are silently sent to Jev. Native request/response/usage
records stay separate from normalized evaluation results.

## Execute and retain the response

`models/runtime.py` selects provider adapters. `models/calls.py` records request,
response and usage through `artifacts/recorder.py`. Provider-specific payloads
stay in `models/adapters/`. Shared chat SSE decoding lives in `models/streaming.py`;
`chat_transport.py` owns network IO, attempt recording and completion handling.

`artifacts/layout.py` maps every stage to its existing deterministic output path.
Read [the artifact guide](../runs/README.md) for files. The refactor preserves
layout version 9, config names, CLI/scripts and historical evidence.

The shared chat transport also applies models/stream_guard.py to visible output
and reasoning separately. Its default limits are 256 consecutive whitespace
characters, or a short exact pattern repeated at least 32 times across at least
256 non-whitespace characters. JSON whitespace inside strings is exempt from the
whitespace rule. Repetition is a configurable heuristic, not semantic validation.
The guard preserves partial evidence, closes the stream and stops the case without
a technical retry. Recorded policy/failure details retain channel and trigger counts;
cancellation confirmation and unavailable final usage are not invented. This covers
OpenRouter and chat_endpoint streams, not the separate Gemini REST adapter.

## Technical retries and output budgets

Transport retry policy remains separate from semantic correction. Attempt files,
partial output and incomplete-usage reporting remain intact. Output-limit failure
does not silently repeat a paid generation or remove content. Generation profiles
and endpoint capabilities continue to determine reasoning and output budgets.

`serving/` is independent of experiment execution. Its `server.py` separates
preflight, running-server checks and metric sampling. `checkpoints.py` inspects
pinned manifests/cache state; `download_progress.py` formats progress; download
commands own network fetching and lifecycle records.

## Live experiment progress and ETA

The read-only observer uses estimates.py for timing history, snapshot.py for
current state and worker forecasting, and display.py for the terminal view. No
model or tokenization calls are made. Source sizes are cached; case timing records
are reread on metadata changes. Forecasts refresh about every ten seconds or at
case boundaries; stream speed uses a bounded recent thirty-second counter window.

History includes completed requests from candidates/failed cases and passed stages
of active cases. It excludes unfinished/aborted requests as successful timing samples.
Model, prompts, concurrency, timeout, routing and guard settings restrict comparable
history. Source length scales a stage only when its observed log-length/time
relationship supports doing so, with small-history shrinkage.

An active-stage forecast conditions on its still running. Exceeding history uses a
labelled long-tail fallback rather than removing the batch forecast or claiming
zero remaining time. Recent output-plus-reasoning character speed contributes only
a modest adjustment: total future output length is unknown. Input characters are
a workload descriptor, never a known remaining generated-token budget.

Forty-eight stable duration scenarios run through the actual worker queue. Their
empirical 10th/90th percentiles give a rough finish range, not a calibrated
confidence interval. A bounded smoothed central estimate reduces display jitter;
tail/limited-history warnings remain visible. Missing stage coverage falls back to
observed overall/recent case throughput once at least three cases have finished,
explicitly labelled as a fallback. No extrapolation appears before adequate evidence.

The display leads with batch remaining time and a local finish-time window,
then finished cases/hour and selected/unfinished-case source characters. Case rows
use c0001-style names, stage/attempt, separate JSON/reasoning counters and recent
character speed. Throughput includes failed terminal outcomes and does not predict
how many faithful or structurally accepted SRs will result. Watching submits no
requests; an existing experiment does not hot-reload the new observer.

## Read completion and verify changes

Use `run.json`, stage validation reports, accepted/candidate paths and usage totals
to distinguish completed generation, structural acceptance and failures.
The refactor has source/import-path inspection only: no tests, compilation,
prompt/example execution or live requests were performed.
