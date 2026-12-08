# Read outputs by stage

SFT teacher-generation configs use output_root under data/sft/; the same batch/case
layout documented here applies there. See
[the SFT generation guide](../configs/experiments/sft-dataset-creation/README.md).
Historical outputs under runs/ stay unchanged.

The readability refactor preserves this layout and all historical files.
artifacts/layout.py owns deterministic paths; artifacts/recorder.py writes them.
Division's source_links.json is the original audit; later source_links/inspection
artifacts reuse it and add current compilation mappings rather than relocating
the same quotes again. Retained source errors remain failures, not a fresh pass.

Observation checkpoint v0.25 retains usable source-audit failures until final
candidate construction. In division/encoding source_links.json and unpacking
inspection.json, unresolved links have status:unresolved and null start/end,
with their errors and affected passage IDs. The raw model output is unchanged.
coverage_check_complete and checked/unavailable passage lists distinguish completed
checks from unavailable ones; source_spans_checked is false for incomplete alignment.

Each validation.json now includes skipped_checks entries with check/path,
status:not_checked and reason. The assembly report and final
05_final/candidate_validation.json retain the stage-tagged list alongside errors.
An error-bearing candidate remains a failed diagnostic result, without accepted
representation.json or reconstruction/judge calls. Missing computational structure
still blocks dependent stages. Historical outputs are untouched.

## Single-call methods

direct v0.11 keeps its input, request, raw response, output.json, inspection.json
and final validation/representation under 02_translation/. Its inspection.json
checks prepared section IDs/headings/order; shared validation.json checks final SR.

direct_compiled v0.1 records its only model stage under
02_translation/01_decomposition/:

| File | Meaning |
| --- | --- |
| input.json, request/response files | The projected sections and the recorded single model request/response |
| output.json | Model-produced complete object labels and section-owned trees |
| compiled.json | Code-produced SPO/group placements and source tree paths |
| declarations.json | Object declarations for explicit literal wrappers |
| inspection.json | Tree structure and tree-to-SR retention; source_spans_checked:false |
| mappings.json | Section/unit record ownership and final structural report |
| validation.json | Combined structural/retained-error outcome |

The model request/response names follow the existing recorder. The common checked
representation remains at 02_translation/representation.json, with accepted SR at
05_final/representation.json. Observation errors produce final candidate.json and
candidate_validation.json instead. Compilation does not add a model call.
Layout version 9 and the staged folders below are otherwise unchanged.

Prepared destinations: development/dcomp1_retained5_low and
development/direct11_retained5_low. Both reuse the same five saved packet snapshots;
no historical output is edited and no new train/test role is assigned.

Staged v0.23 may use translation.validation_mode:observe. Every continued failed
check retains valid:false/can_continue:true in its stage validation.json; unusable
handoffs mark downstream checks blocked with no model calls. A generated SR with
any retained errors is saved as 05_final/candidate.json and
candidate_validation.json, not accepted representation.json. run.json records
pipeline_valid:false and candidate_with_validation_errors; the case remains failed.
Batch rows include candidate_representation so completed generation with errors is
distinguishable from failure before a candidate exists. Error-free outputs retain
the accepted layout. Historical artifacts are not modified.

Element-scoped reconstruction now saves 05_final/reconstruction.json with element IDs
and numbered sentence records, alongside readable reconstruction.txt. Judge styles
binary/partial/granular all receive the full selected reasoning and reconstruction
in one call per case, returning separate element results in one response.
The raw call and validation live under 04_evaluation/reconstruction/.
elements/0001, 0002, etc. contains extracted judgments, not extra calls; elements.json retains
completed/failed/not-run status and judgment.json is the completed case rollup.
Batch evaluation_elements.csv complements the case table. See
[the current contracts and score meanings](../docs/EVALUATION_EXECUTION.md).
This increment was source-inspected only, without tests or model calls.

Reconstruction configs with target_run append 03_reconstruction and 04_evaluation
to the selected original case folders, plus 05_final/reconstruction.txt. The same
root receives refreshed summary/evaluation reports. continuations/<id>/ retains
the supplied config/manifest and original batch/case metadata before extension;
translation artifacts, packet text, review notes and final SRs are never overwritten.
Prior downstream attempts are refused, not retried automatically.

Current layout v9 keeps each new case in pipeline order. Staged v0.22 removes the
identity-group call and uses 02_translation/06_assembly again. Top-level folders
remain unchanged from v7. Recorded v8 paths retain 06_identity and 07_assembly;
imported historical translation folders keep their exact original subpaths.

```text
02_translation/
  01_entities/     initial flat entity registry
  02_references/   minimally resolved passages using that registry
  03_division/     source-supported description units
  04_unpacking/    connected property trees, introducing only needed nodes
  05_encoding/    pending labels, compiled SPOs/groups, allocated literals
  06_assembly/    final source mappings and structural validation
```

The general case layout remains:

```text
cases/c0001/<short-run-id>/
  01_inputs/                    source packet, supplied SR and reuse provenance
  02_translation/               generated or retained original translation evidence
    corrections/                only when enabled and attempted
  03_reconstruction/            SR input, prompt, raw verbalization and checks
  04_evaluation/reconstruction/ source/candidate pair, prompt, report and checks
  05_final/                     available accepted SR and reconstructed text
  run.json
```

Saved-SR manifests may supply translation_directory. Original translation files are
copied unchanged into the fresh case after checking the SR matches; file hashes are
recorded in 01_inputs/translation_origin.json. Reused outputs are provenance and do
not add translation calls to the new experiment. Existing runs are not relocated.
Readers/monitoring use their recorded layout version for older numbered folders.
The current v0.9 verbalizer/v0.2 judge profile is prepared, not run; prior user-run
v0.8/v0.1 evidence remains under development/v20t2_recon_ds_judge_haiku55.

Staged v0.18 keeps the existing stage folders. In 02_translation/05_encoding,
output.json contains only the model's pending object labels. compiled.json contains
code-produced SPO/group placements and record_sources paths into unpacking output.
declarations.json audits literal IDs, inspection.json checks tree retention, and
source_links.json maps source units to compiled records. Final SR files retain v0.2.
Old runs keep their original model-written encoding outputs. The authorized
[v0.18 pilot](development/v18t2di_none/review.md) completed both cases with first-pass
structural acceptance, saving compiled outputs normally. Selected source inspection
still finds semantic defects. No separate automated tests, reconstruction or judge ran.

Historical layout v5 added `06_evaluation/reconstruction/` for configured reconstruction judging.
Standalone evaluation writes fresh `runs/evaluation/<experiment_id>/` experiments;
integrated evaluation uses the same stage after reconstruction. Each experiment
retains `evaluation_records.json`, `evaluation_summary.json` and `evaluation_cases.csv`.
Semantic fail/uncertain verdicts are completed judgments; technical failures and
unstarted cases stay separate. See [the evaluation guide](../docs/EVALUATION_EXECUTION.md).
This integration has source inspection only, with no tests or model execution.
Historical layouts and outputs are unchanged.

Preceding layout v6 uses `cases/c0001/<short-run-id>/` for retained experiments. Full packet
identities map to these folders in summary.json (case_directories) and packets.json;
timestamps are metadata fields. Standalone case IDs are also short. Numbered stage
folders remain unchanged. Older packet/timestamp examples below describe retained
layouts. New execution uses centralized Windows extended paths and a storage preflight;
short temporary filenames and local replacement retries reduce recording failures.
Progress-write failures are warnings; essential responses remain mandatory artifacts.

The config-driven launcher now writes new development/silver-generation experiments as:

```text
runs/<purpose>/<experiment_id>/
  experiment.json              resolved settings, model policy and config fingerprints
  packets.json                 ordered membership, packet hashes and selection provenance
  packet_validation.json       exact-source input checks
  summary.json                 progress, outcomes, unstarted cases and aggregate usage
  cases/<packet_id>/<run_id>/   existing numbered case artifacts
```

An existing experiment directory is refused; choose a new ID for an explicit rerun.
There is no automatic resume. The original flag-based batch command keeps its existing
directory layout. Historical artifacts have not been moved. Direct-call layout
changes remain future work; saved-result reconstruction evaluation
is now implemented as described above, pending live verification.

The prepared `scripts/run_comparison.py` launcher groups direct/staged conditions under
`runs/comparisons/<run_id>/`. `comparison.json`, `template.json`, `configs/` and
`summary.json` record selection/settings and condition outcomes. Each condition keeps
its ordinary experiment directory at `<purpose>/<system>/` below that root (the current
template uses `evaluation/direct/` and `evaluation/staged/`). Case layouts are unchanged.
This is translation execution organization, not a semantic comparison report. Existing
run IDs are refused; a failed condition stops the launcher. No comparison was executed
for this increment. See [the run log](../docs/EXPERIMENT_RUN_LOG.md) for commands.
The authorized [two-case Gemini check](development/g2/review.md) completed the configured
direct route: two calls/attempts, first-pass structural acceptance for both cases, and
22,014 reported tokens. Source spot checks still found semantic issues. The longer-ID
zero-call path failure remains preserved alongside the successful run.

Runs are organized by experiment and packet. Inside each timestamped run, numbered
folders follow the pipeline. The folder layout is defined deterministically by the
`spo_legal/artifacts/layout.py` path helper. Read `run.json` for status and `05_final`
for available results. The 28 October execution extraction retains this layout v3;
the revised experiment/condition and direct-call organization in the experiment system
plan remains pending. No saved runs were moved or regenerated by that extraction.

The subsequent authorized [Bale Bandung direct/staged check](development/20261028-r1/review.md)
completed both Gemini translation-only executions after the extraction and root cleanup.
Direct used one call; staged completed all three internal steps. Four calls/attempts
reported 33,152 tokens, with no correction, reconstruction, retries or automated suite.
Both SRs passed structural checks; source review still found location reconciliation
errors and relationships hidden in staged object labels. This is one-case execution
evidence, not a general semantic-quality result. Older evidence below remains retained.

Artifact layout v3 adds staged translation subdirectories without moving older outputs:

```text
02_translation/
  input.json                original IDs/text projection
  01_references/
    input.json / system.txt / user.txt / prompt.txt / request.json
    response.txt / output.json / validation.json / metadata.json
    resolved.json           shared objects and complete resolved passages/context
    replacements.json       code-derived reference spans in original/resolved text
  02_decomposition/
    input.json / system.txt / user.txt / prompt.txt / request.json
    response.txt / output.json / validation.json / metadata.json
    source_links.json       unit coordinates and section membership
    tree.json               nested view derived from checked parent links
  03_graph/
    input.json / system.txt / user.txt / prompt.txt / request.json
    response.txt / output.json / validation.json / metadata.json
    mappings.json           initial unit-to-record and occurrence-to-object mappings
  representation.json       assembled initial SR
  validation.json           shared final-SR structural checks
```

Files appear only when their stage reaches that boundary. `run.json` records failed
and unrun translation stages; it does not fabricate downstream outputs. Correction
is disabled initially for staged. If explicitly enabled, the existing final-SR repairs
use `03_corrections/`; intermediate repair is not implemented. Batch summaries retain
unstarted packet IDs when `--stop-on-failure` halts the batch.

The first [staged v0.1 attempt](development/20261027-staged-v01-hard-three/review.md)
ran Bondowoso, Bale Bandung and Sleman. All failed reference validation before any
resolved handoff, decomposition, graph or final SR. Three normal requests used 31,204
tokens. The review compares the retained direct baselines and records overlaps,
nonexistent occurrences, substring anchoring and meaning risks. No fixes, reruns,
automated tests, correction, reconstruction or independent judge were performed.

The latest [staged v0.3 run](development/20261027-a3/review.md) completed Bale Bandung
structurally, rejected Bondowoso's changed source, and reached the output limit in
Sleman's decomposition. Six calls used 63,928 reported tokens; source review found
semantic errors in the accepted SR. V0.4 now carries fixed article/element membership
and defaults to a configurable 24,576-token ceiling, but has not been run. Its structured
development manifest is at `data/development/staged/manifest.json` in the project root.

The latest [direct v0.10 source review](development/20261026-direct-v010-five-case/review.md)
records four structural completions and Bale Bandung's correction-created cycle.
Only Sukoharjo was first-pass valid. Some role/item links improved, but accepted repairs
introduced false self-relations and erased definition targets. Ten calls/attempts
reported 103,891 tokens. No reruns, fixes, reconstruction, judge or test suite were run.

The preceding [direct v0.9 source review](development/20261026-direct-v09-five-case/review.md)
records four structurally accepted SRs and Bale Bandung's rejected initial reference
cycle. One case was first-pass valid and three required correction. All eight calls
completed, totaling 77,737 reported tokens. Source inspection found definition loss,
incorrect roles and missing links in accepted outputs. No reconstruction or test suite
was run. This is development evidence, not an independent semantic-quality result.

The preceding [direct-refactor verification](development/20261025-direct-refactor-five-case/verification.md)
ran the original five substantive cases in translation-only mode. Four saved valid
final SRs; Bondowoso was rejected for a cycle detected after reference correction.
All eight model calls completed without transport errors and normalized usage was
recorded. This checks execution and structural acceptance, not semantic faithfulness.

```text
<run>/
  run.json                  mode, status, settings, stages, usage, accepted-attempt path
  review.md                 source / SPO / reconstruction inspection
  failure.json              present when the run fails

  01_inputs/
    packet.json             original selected source packet
    representation.txt      supplied core for manual-only verbalization

  02_translation/
    input.json              passage/context IDs and text actually selected
    system.txt / user.txt    separate model roles
    prompt.txt              readable combined prompt
    request.json            exact credential-free request sent
    response.txt            raw model response or supplied fixture
    representation.json     parsed initial output
    validation.json         initial structural result
    metadata.json           provider/stage result

  03_corrections/
    01/
      input.json            source + previous assembled SR + validation feedback
      system.txt / user.txt / prompt.txt / request.json
      response.txt          raw proposed edits
      edits.json            parsed proposed edits
      edits_validation.json edit shape and scope checks
      representation.json   SR assembled by Python after edits pass
      validation.json       remaining structural errors
      preservation.json     whether unaffected content survived
      metadata.json         provider/stage result
    02/                     same structure for the next eligible attempt

  04_verbalization/
    input.json              accepted semantic core only
    system.txt / user.txt / prompt.txt / request.json
    response.txt            raw reconstructed prose
    metadata.json           provider/stage result

  05_final/
    representation.json     accepted core, ready to inspect or reuse
    validation.json         validation for that accepted attempt
    reconstruction.txt      completed reconstruction
```

Folders/files appear only when their stages run. A manual verbalization skips
`02_translation`; its supplied core and initial checks live under `01_inputs`.
Fixture stages make no requests, so they omit `request.json`. Failed or incomplete
stages retain whatever was produced before failure.

`translate` (or batch `--translation-only`) stops after saving the accepted SR and
validation under `05_final`. It has no `04_verbalization` folder or final reconstruction.
Its `run.json.mode` is `translate_only`, and `reconstruction_outcome` is `not_requested`.
`run` keeps the complete round trip; `verbalize` reconstructs a saved SR in a new run.

New runs include a `usage` object in `run.json`, with per-stage details under
`usage.stages`. Batch `summary.json` has usage per case and across all cases. Read
`reported_tokens` together with `usage_complete` and `unreported_attempts`: counters
can be partial when a provider fails or omits usage. Missing values are `null`; fixture
stages have zero model usage. HTTP retry counts are separate from correction calls.
Cached input and thinking counters are not added to provider totals. No extra usage
file is created, and historical runs keep their original metadata.

## Read a result without searching every attempt

Open `05_final/representation.json` and `reconstruction.txt`, then inspect the source
packet and `review.md`. The final core and validation are byte copies of the accepted
attempt. The initial failed output remains under translation; it is never replaced by
the corrected result.

`run.json` → `validation.accepted_representation` identifies the accepted attempt's
relative path, such as `03_corrections/02/representation.json`. The `artifacts` mapping
also points to final outputs. If verbalization fails, the accepted core remains available
but no final reconstruction is produced. If no core is accepted, there is no `05_final`.

For a correction, follow `input.json` → `response.txt` / `edits.json` →
`edits_validation.json` → `representation.json` → `validation.json` / `preservation.json`.
If edits fail scope or shape checks, no assembled candidate is written. Invalid JSON
retains the raw response and edit-validation report but has no parsed `edits.json`.
The next eligible attempt receives the latest assembled SR and new reference errors.
Role files and `request.json` preserve exact model input; metadata records versions,
hashes, provider details, and available usage.

This describes correction v0.7 (`response_contract: reference_edits_v1`). Historical
corrections through v0.6 returned whole cores: their raw response is the full SR, they
have no edit files, and their `input.json` records `previous_response`. Historical
artifacts keep their original bytes and metadata; the overall layout version stays 2.
In new runs, `corrections[].edits_valid` describes edit checks, while `valid` and
`error_count` describe the assembled SR and stay `null` if no candidate was assembled.

## Experiment directories

```text
runs/
  README.md
  index.json
  development/
    20261008-five-case-baseline/
      review.md / summary.json / packet_validation.json
      <packet_id>/<timestamp>_<id>/
    <new experiment>/<packet_id>/<timestamp>_<id>/
  manual/
    bondowoso/<timestamp>_<id>/
  fixtures/
    <timestamp>_<id>/
  evaluation/       the thesis runs: translation, <prefix>-test100-recon-deepinfra,
                    <prefix>-test100-subq-snap13 (pairs/, answers/, records, summary),
                    <prefix>-test100-decider-v14-3
  report/<judge>/   the Chapter 4 report from scripts/eval/03_score.py
  archive/evaluation/  superseded reconstruction and judge runs
```

The evaluation folders and their steps are described in
[scripts/eval/README.md](../scripts/eval/README.md).

The CLI defaults to `runs/development`. Use `--output-dir` to name an experiment or use
`scripts/run_batch.py` for a new manifest-based batch. Put fixture outputs under
`runs/fixtures` and manual model verbalization under `runs/manual`. Active scripts
belong in `scripts`, not among retained outputs.

The [index](index.json) identifies the historical successful Ad 2 batch and manual
Bondowoso reconstruction, both using v0.1, alongside the retained
[2026-10-20 substantive development batch](development/20261020-five-case-events-v07/review.md).
The latter uses v0.2 and translator/correction/verbalizer prompts 0.7/0.6/0.5. Four cases
completed and Wonosari failed correction validation. Source review records meaning
errors separately from execution status. These cases are not a held-out benchmark.

The subsequent [restricted-edit batch](development/20261020-restricted-edits-v07/review.md)
uses prompts 0.7/0.7/0.5 and the same v0.2 schema. All five cases completed; four used
one correction. Scope reports passed, but some repairs erased content by replacing
meaningful arguments with `null`. Its review separates that loss from structural success.

The [2026-10-22 translation-only batch](development/20261022-seven-case-translation-v08/review.md)
uses translator/correction 0.8/0.7 and adds Ciamis 180/2014 and Sleman 399/2019 to the
original five substantive packets. All seven completed structurally: two first-pass,
five after one repair. There are no reconstruction calls. Reviews record 40 erased
targets, two damaging self-relations, and substantial omitted reasoning in Sleman.
The frozen seven-case manifest and per-case reviews are inside that experiment.

## Historical layout migration

The retained six runs now use the same stage layout as future runs. Requests, responses,
cores, checks, and reviews were moved without changing their bytes. `run.original.json`
preserves the original metadata; `run.json` updates navigation to the new paths.
`layout_migration.json` records old/new locations and original hashes. Correction input
sidecars reconstructed from saved artifacts are explicitly marked as reconstructed.

Old source paths inside historical packets are evidence of their original configuration.
Current byte-identical XML snapshots are in `data/sources`; historical requests are not
rewritten to resemble a new experiment. Final core copies and updated navigation metadata are
derived additions, not new model results. The completed migration utility has been removed;
these records are retained only for traceability.

New outputs are ignored by Git; the selected baseline, manual run, and 2026-10-20
development batch are explicitly retained. The latest batch includes failed attempts,
not just accepted outputs. Its files disable Git line-ending conversion so recorded
artifact hashes survive checkout. Remove obsolete experiments deliberately, keeping
failed attempts within each retained experiment. Future runs need no migration step or
generated README. This file is the single output-layout reference.
