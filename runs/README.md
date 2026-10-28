# Read outputs by stage

Runs are organized by experiment and packet. Inside each timestamped run, numbered
folders follow the pipeline. The folder layout is defined deterministically by the
pipeline's path helper. Read `run.json` for status and `05_final` for available results.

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
```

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
