# Follow one run through the code

Direct SFT is a separate package, `training/`, with explicit prepare/profile/train/export
commands and its own optional dependencies. It reuses packet projection, direct prompt
compilation and final SR validation; it does not submit teacher/verbalizer/judge calls.
See [the SFT implementation guide](SFT_IMPLEMENTATION.md) for files and current runtime
verification limits. Existing `spo_legal` inference and serving remain independently owned.

The boundary is **prepared packet -> translation -> SR checks -> optional
reconstruction -> optional judging**. Translation represents explicit source
meaning; none of these workflow components performs legal inference.

For the current RQ/configuration handover, read
[WORKFLOW_EXPERIMENTS.md](WORKFLOW_EXPERIMENTS.md). The retained direct, compiled-direct
and staged routes are joined by three-call core, section unpacking, and
progressive unpacking variants. See [workflow configurations](RQ2_CONFIGURATION_DESIGN.md).

## Responsibilities

| Area | Responsibility |
| --- | --- |
| `inputs/` | Read manifests/packets (`packets.py`) and select the fixed-section translation input (`prepared.py`) |
| `checks/` | **Every check**, grouped by the boundary it guards; see [CHECKS.md](CHECKS.md) |
| `translation/registry.py` | Map each `translation.system` config value to its workflow |
| `translation/workflows/` | One file per workflow (`a0_direct_sr.py` … `c1_progressive_unpacking.py`) |
| `translation/steps/` | One file per model call: prompt section, schema, input view and consumer |
| `translation/runner.py` | Run one step: save input, call, check, record the handoff report |
| `translation/compile/` | Compile checked trees and labels into SPOs, groups, literals and sections |
| `translation/stages.py`, `schemas.py`, `rendering.py`, `prompting.py` | Saved stage IDs and prompt versions, response schemas, input views, prompt building |
| `translation/state.py` | Which step adds each key to the handoff dict |
| `execution/configuration.py` | Resolve translation experiment settings and runtimes |
| `execution/experiment.py` | Dispatch the configured operation |
| `execution/runners/` | Execute workflows; see the runner table below |
| `execution/progress/` | Observe saved state, render progress and estimate remaining time |
| `execution/reports/` | Build case rows, outcome counts and normalized usage totals |
| `models/` | Prepare/submit recorded requests through provider adapters |
| `artifacts/` | Record files and metadata at deterministic paths |
| `representation/schema.py` | Parse SR JSON; versions, section access and provider schemas |
| `reconstruction/`, `evaluation/` | Own their procedures, schemas and prompts; their checks are in `checks/` |
| `serving/` | Download models and supervise servers independently of experiments |

Shared low-level files stay at the package root: `storage.py` handles safe
filesystem writes and Windows paths; `config_values.py` checks primitive config
values. `errors.py` and `diagnostics.py` hold error categories and user hints.
Data preparation imports `inputs/prepared.py`, `inputs/packets.py`,
`checks/inputs/packet.py` and `checks/policy.py`.

### One workflow, read top-down

Every workflow file declares its config name, prompt folder and ordered steps:

```python
class FiveCallWorkflow(StagedWorkflow):           # translation/workflows/a3_five_calls.py
    name = "staged"
    prompt_folder = "a3"
    steps = (ENTITIES_STEP, REFERENCES_STEP, DIVISION_STEP, UNPACKING_STEP, LABELS_STEP)
```

`StagedWorkflow.translate` (in `workflows/base.py`) runs each step through
`StepRunner`, marks later stages `blocked` after a stopping check, then
assembles the SR. b1 only overrides `calls` (one call per section) and c1 adds
a skip condition to its expansion call. Each `*_STEP` in `translation/steps/`
names the `checks/steps/` module its consumer calls first.

Workflow attributes replace former config-name special cases:
`default_max_output_tokens` and `stops_batch_on_failure` (True only for a3).

Retired on 22 November 2026 (code in `deprecated/legacy_retire_20261122/`): a0's
LLM reference correction (`correction/`, `checks/correction.py`; its job is now the
code repair `undeclared_reference`), the old `run.json` field `translation_outcome`
(use `translation_report.outcome`), SR schema 0.3 with identity groups, and the
v0.3 judge-response reader. Configs may still say `"correction": false`; any other
correction setting is refused (`reference_correction_retired`).

## Follow the validation boundaries

| Boundary | Start here | What is checked |
| --- | --- | --- |
| Batch input | [`checks/inputs/packet.py`](../spo_legal/checks/inputs/packet.py) | `check_manifest` checks packet identity and source metadata. `check_packet` verifies the source hash and exact text at the recorded slice coordinates. See the batch's `packet_validation.json`. |
| Translator input | [`inputs/prepared.py`](../spo_legal/inputs/prepared.py) | `select_prepared_input` checks passage IDs and text (`checks/inputs/packet.py`), then article/element membership, order and overlap (`checks/inputs/prepared.py`). This provides the fixed section layout used during generation. |
| Intermediate calls | [`checks/steps/`](../spo_legal/checks/steps/__init__.py) | One module per call, named like its `translation/steps/` file. `translation/runner.py` parses each response, runs the consumer inside a `validation_scope` and records `validation.json`. |
| Final SR | [`checks/final_sr/verdict.py`](../spo_legal/checks/final_sr/verdict.py) | The one final verdict, computed at acceptance for every workflow and mode: the graph contract (`structure.py`) plus the fixed sections (`sections.py`). Steps do not repeat it. `preservation.py` and `unknown_markers.py` are compile-time audits. An SR with any error is kept as `05_final/candidate.json`; only a0's reference correction can turn a failed verdict into acceptance. |

The batch verifies source files before running cases. Single-case translation
checks the prepared packet shape and membership before sending text.
Intermediate input comes from that prepared packet or from a checked response.
For example, Label receives the pending IDs collected by Unpack. The runner
saves the input at each call. It uses the preceding handoff's validation and
does not rerun the packet provenance checks between model calls.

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
| `runners/case/` | One packet/SR: `run.py` (`execute`), `load_input.py`, `acceptance.py`, `downstream.py`, `failures.py` |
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

The single-case runner is a package. `run.py` holds `execute`: setup and metadata,
then `load_case_input` → `accept_representation` → `run_downstream`. A stop is
classified by `failures.py` (diagnostic, resumable or terminal, no-SR report).
Recorded calls belong to `models/calls.py`; recording belongs to
`artifacts/recorder.py`, not to individual workflow runners.

SFT dataset creation uses scripts/prepare_sft_dataset_creation.py to materialize
standard experiment configs and selection CSVs from a pinned plan. It does not
implement another runner or submit calls. Each config reuses experiment.py and the
existing batch/case path; output_root places its artifacts under data/sft/.
Steps and settings: [scripts/sft/README.md](../scripts/sft/README.md) and `configs/sft/`.

## Prepare and verify input

`checks/inputs/packet.py` checks the packet's source contract. The prepared-input
projection in `inputs/prepared.py` then fixes article/element membership, headings
and passage order. Ad 1 is included when prepared; context outside those
reasoning sections is not sent to translation.

For example, a source slice claiming offsets for `rumah Budi` must equal those
exact characters. The check verifies the slice, not whether Budi owns the house.

## Prompts and demonstrations

`translation/prompting.py` reads each call's instructions (one
`<!-- call: Name -->` section of the workflow's `prompt.md`) and its story
selections (`examples.json`). The seven folders (six RQ2 workflows and extra-a5) are listed in `PROMPT_FOLDERS`.
Direct final-SR generation checks section identity/order and final SR structure.
Direct trees additionally checks tree shape and tree-to-SR retention. It requests
no source excerpts, so `source_spans_checked:false` is explicit; source coverage
is not claimed.

The shared `prompts/examples.py` loads and displays grouped demonstrations and
records the effective selection and example hashes; `checks/examples.py` checks
their shape, unique IDs and, for direct workflows, the endpoint's SR/tree
contract. Principle/guidance text is part of the example hash. Groups guide
demonstrations; they introduce no new SR fields or claimed semantic validation.
See the prompt guide's example map.

## Staged inputs, outputs and checks

| Call | Input -> output | Checks (all under `checks/`) |
| --- | --- | --- |
| Entities | Fixed element passages -> entity ID/label dictionary | Dictionary shape, readable unique IDs and nonblank labels in `steps/entities.py` |
| References | Passages + entity dictionary -> rewritten passages | Matching passage IDs and order, preserved line breaks and literal `_unk_` counts in `steps/references.py`, which also builds the diff saved as `rewrite_audit.json` |
| Division | Resolved element text -> ordered description units with source fragments | Section membership in `steps/division.py`; exact quotes, occurrence, ordering, actual interval overlap and lexical coverage in `steps/source_alignment.py` |
| Unpacking | Resolved text + descriptions + referents -> property trees | Root ownership, edge shapes, groups, content references, cycles and pending IDs in `steps/trees.py` |
| Labels | Existing referents + trees + pending IDs -> missing labels | New labels must match the pending IDs and avoid redeclaring existing objects in `steps/labels.py`. This hands the trees and labels to the compiler. |

### How call combinations affect the checks

| Workflow | How the checks run |
| --- | --- |
| `a0` Direct SR | One response goes through the prepared-section and final graph checks. This route produces no separate reference, division or tree handoff. |
| `a1` Direct trees | `steps/direct_trees.py` checks section IDs and the object dictionary, `steps/trees.py` the trees; then the graph is compiled and checked. This response has no division citations. |
| `a2` Three calls | The Entities+References step checks Entities then References within one response. Division is separate. Unpack+Label checks trees first, collects pending IDs, and checks the inline labels against those IDs. Each combined call writes one handoff report. |
| `a3` Five calls | Each of the five ordinary responses receives its own handoff report. |
| `b1` Section unpacking | Each section call checks its target roots and collisions with earlier sections (`steps/section_unpacking.py`), then the merged trees are checked before Label. |
| `c1` Progressive unpacking | `steps/progressive.py` checks the draft and its marked targets. If any require expansion, it checks that response against the pending targets and rechecks the filled trees before Label. |

### Examples of handoff failures

- **References:** changing `belum menjual` to `menjual` appears in
  `rewrite_audit.json` for review. Removing `_unk_` also emits the validation
  error `changed_unknown_marker_count`. The meaning of the edit and the
  antecedent chosen require source comparison.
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

Division audits its exact source citations once; Unpacking reuses that audit.
Progressive unpacking also uses the same excerpt locator for newly declared
expansion targets. Compilation checks the preservation of the trees it receives.

## Compilation and final SR checks

The last staged call supplies labels. `translation/compile/trees_to_spo.py`
deterministically turns each represented tree edge into an SPO and builds
explicit AND/OR groups; `literals.py` declares explicit `{"value": "..."}`
literals and `assembly.py` places the records in their fixed sections. No model
interprets the source here. Structural compilation guards live in
`checks/compilation.py`.

`checks/final_sr/preservation.py` checks that the compiler retains the supplied
tree's edges, targets and alternatives. For example, an OR branch containing two
properties stays one bundled alternative. This checks conversion fidelity to
the tree. A mistaken tree can still pass. `final_sr/sections.py` holds the direct
section check and `final_sr/unknown_markers.py` the compiled graph's literal
`_unk_` audit.

`checks/final_sr/structure.py` checks the final dictionary/sections, exact record
fields, ID uniqueness, declarations, reference/group integrity and supported values.
For example, an SPO referring to `kamera` without a declared object or record ID
fails `undeclared_reference`; an existing ID with the wrong real-world meaning
cannot be detected by that check. Literal `_unk_` guards check referenced-content
presence, not complete unknown-token meaning or coverage.

## How a failed check behaves

`checks/policy.py` gives every check one of three kinds; [CHECKS.md](CHECKS.md)
lists each code by step with an example (generated from `checks/catalog.py`).

- 🛑 `require(...)`: structure the next step cannot work without (bad JSON shape,
  changed section IDs, no usable unit). The step stops; later steps are `blocked`.
- 🔧 `repair(...)`: code fixes the data exactly and records what it did, e.g. a
  missing label made from its ID, a rewritten passage matched by ID, a broken unit
  dropped on its own (like a compiler continuing past one failed declaration).
- 📝 `diagnose(...)`: recorded only; nothing changes (source spans, `_unk_` counts,
  unused labels, the compiler's self-check).
- `skip_check(...)`: a check whose input was unavailable (`not_checked`, with a reason).

Mode `observe` (default) applies repairs and records diagnostics; `strict`
(debugging) stops on every repair or diagnostic too. Findings are collected per
step in a `Findings` object through a `ContextVar`, so concurrent cases do not
share them. Each step's `validation.json` has `errors`, `repairs`, `diagnostics`,
`skipped_checks` and a `status`.

Repairs and diagnostics never reject an SR. The final SR is repaired where code
can do it exactly (`checks/final_sr/repairs.py`: undeclared references declared,
a0's prepared headings restored), then gets one verdict (`final_sr/verdict.py`).
Only a failed verdict makes `05_final/candidate.json`; reconstruction and judging
do not run on it. No deterministic check certifies meaning: that is the
evaluation's job.

## Translation outcome reporting

Each translated case records a `translation_report` in `run.json`; the batch
summary totals `translation_outcome_counts`.

- `succeeded`: valid SR, no repairs or diagnostics anywhere.
- `succeeded_with_findings`: valid SR; `repair_count`, `diagnostic_count`,
  `repair_codes`, `diagnostic_codes` and `finding_stages` say what was found.
- `failed_no_sr`: a 🛑 check (or generation) stopped the case before an SR existed.
- `failed_final_sr`: the final-SR verdict failed; the SR is a candidate.

Both `succeeded` outcomes are reconstructed and judged. `checks/outcome.py`
classifies each case; `execution/reports/translation.py` counts the outcomes.

## Reconstruct and judge

The case runner calls `reconstruction/procedure.py` with the accepted SR only.
The verbalizer input contains shared object labels and ordered reasoning blocks;
organizational headings/source passages are excluded. Its checks do not repair SR.
`checks/reconstruction.py` validates ordered element IDs and sentence arrays (🛑);
a lost `_unk_` is a 📝 diagnostic (`reconstruction_diagnostics` in `run.json`). Code
assigns sentence IDs and saves reconstruction.json alongside readable prose; the
model's sentence segmentation and semantic fidelity are not proven by this check.

`evaluation/configuration.py` selects backend `llm` (default) or `jev`.
`evaluation/units.py` reuses prepared source membership
and aligns reconstruction by exact element IDs. `evaluation/procedure.py` makes one
call per case containing all element passage/sentence inventories. One response
contains ordered element results. `evaluation/llm/` owns generative prompts,
configuration, backend and the response schema (`schema.py`); its response check is
`checks/evaluation/llm_judgment.py`, and `llm_judgment_legacy.py` retains the older
parser. `evaluation/jev/questions.py` builds native Choice questions from existing
units; `checks/evaluation/jev_answers.py` checks question coverage and
probability/choice shape. Pair alignment checks are in `checks/evaluation/pairs.py`.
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

The shared chat transport also applies `checks/generation/stream.py` to visible output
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
The 20 November restructure (checks/, inputs/, translation/workflows and steps)
was verified by replaying saved model responses through every workflow and
comparing all saved artifacts with the pre-restructure code; no live requests ran.
