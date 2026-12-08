# Codex Luna sectionizer

Locate judicial reasoning in supplied XML and produce source-linked candidate packets.
Workers propose locations; Python copies exact text and checks the selection's structure.
Successful packets still require the researcher's chosen content-review procedure.

## Active files

| File | Role |
| --- | --- |
| [coordinator.md](prompts/coordinator.md) | Coordinator task: process the listed CSV queue using fresh workers. |
| [sectionizing.md](prompts/sectionizing.md) | Extraction instructions, included directly in each saved request. |
| [config/selection.schema.json](config/selection.schema.json) | Selection v4 contract with explicit line/column coordinates. |
| [scripts/batch.py](scripts/batch.py) | Initialize common inputs/code and generate complete requests. |
| [scripts/progress.py](scripts/progress.py) | Prepare/reopen one batch and refresh its live progress table. |
| [scripts/build_packet.py](scripts/build_packet.py) | Build one candidate packet and report. New batches use builder 0.9.4. |
| [scripts/frozen_runtime.py](scripts/frozen_runtime.py) | Authenticate and execute the batch's archived builder/dependencies. |
| [batches/corpus/manifest.json](batches/corpus/manifest.json) | Frozen collection plan; lists of at most 250 XMLs. |
| [CODEX_ENVIRONMENT.md](CODEX_ENVIRONMENT.md) | Recorded environment information; not evidence of resolved model behavior. |

Reusable audit, XML reading, collection planning and export code lives in root-level
`data_preparation/`. See the [preparation guide](../../docs/DATA_PREPARATION.md).
Development CSVs, manual examples and timestamped pilot outputs are now in
`deprecated/codex-luna-sectionizer/` at the project root. The earlier README is retained
there with the historical findings. Active outputs contain the named collection batches.

## Plan and run batches

The collection plan is step 2 of the data preparation,
`python scripts/data/02_plan_batches.py`, with its settings in
`configs/data/pipeline.json`. See [scripts/data/README.md](../../scripts/data/README.md),
and [03_sectionize.md](../../scripts/data/03_sectionize.md) for running Luna.

The current plan uses supplied metadata: theft first, proportional other known
categories next, unclassified sources last. These are collection assignments, not
experimental splits. Existing plans are not overwritten.

Use `prompts/coordinator.md` in a fresh coordinating Codex session. It assigns one XML per fresh
Luna worker with up to three concurrent workers and records real worker metadata.
Each worker receives the exact saved `request.txt`, including instructions and schema.
The worker saves a selection and invokes the builder once for that started case.

```powershell
python -B -X utf8 data_preparation/codex_luna_sectionizer/scripts/progress.py prepare --batch-csv batches/corpus/01_theft/theft_001.csv
```

Use the returned `batch_dir` for later operations. Preparation creates one
`outputs/<CSV-name>/` directory or reopens it. A single existing `run_001` layout is
reused. CSV membership/order must match the frozen assignment list. Source paths are
corpus-relative; `--corpus-root` supplies a different corpus location explicitly.

```powershell
python -B -X utf8 data_preparation/codex_luna_sectionizer/scripts/build_packet.py --batch-dir "<batch-dir>" --case-id "<XML-ID>"
python -B -X utf8 data_preparation/codex_luna_sectionizer/scripts/progress.py refresh --batch-dir "<batch-dir>"
```

The coordinator refreshes after launches and completions and before ending a session.
It dispatches only `not_run` rows, drains active workers before a planned pause, and
preserves errors. Use `progress.py`; the old `batch.py finalize` command is not used
for continuation because it creates artificial reports for unstarted rows.

| Live CSV status | Meaning |
| --- | --- |
| `not_run` | No started attempt; eligible for assignment. |
| `running` | Assigned worker or partial artifacts without a confirmed ending. |
| `succeeded` | Mechanically valid packet; report says `candidate_needs_review`. |
| `failed` | Failed attempt; retain and exclude from ordinary export. |
| `skipped` | Unreliable selection declined; retain its reason. |

Only the coordinator updates `cases.csv` through `progress.py`. Finished/failed/skipped
cases are not automatically retried. Interrupted running attempts require their state
to be resolved before reassignment. Temporary launch capacity and genuine resource
exhaustion are execution conditions, not packet-quality findings.

## Output files

```text
outputs/<CSV-name>/
  01_inputs/
    <CSV-name>.csv          frozen membership/order
    coordinator_prompt.md  initialization prompt
    selection.schema.json  selection contract
    code.zip               actual builder/dependencies, stored once
  batch.json               settings, workers, fingerprints and totals
  cases.csv                live row-ordered progress
  cases/<XML-ID>/
    request.txt            exact assigned task
    selection.json         proposed locations and observations
    report.json            mechanical checks, errors and timing
    packet.json            candidate when valid
```

Cases and new snapshots keep the original XML filename. `source_snapshots/` is a shared
byte-preserved store used by active and historical packets; older hash-named copies
remain because saved records reference them. SHA-256 detects byte changes; it does
not certify a correct legal selection.

## Selection and packet boundary

Select the outer reasoning block, each actually examined charge/article, and its
complete element discussions including Ad 1. Include substantive reasoning outside
elements, such as rejection of an intermediate charge; exclude the final overall
conclusion. Routine setup becomes supporting context. A reasoning-only analysis is
allowed when no new element discussion appears.

Coordinates use 1-based lines and 0-based Unicode character columns, with exclusive
ends. They count original decoded XML characters, including indentation. Workers
calculate and preview spans before building. Two elements on one physical line become
separate exact fragments. Boundary quotes and verbatim descriptive-label checks are
not used; `charge`, article labels and headings still need content review.

The builder checks selection shape, bounds, ordering, hierarchy, nonoverlap, nonempty
analysis content and copied source text. The packet stores `source`, `passages`,
`context`, `analyses` and `selection`; the index references the existing text slices.
Translation currently reads passage/context IDs and text, not the index explicitly.

Existing batches keep their exact code ZIPs. Runtime 1.4 loads the older archived
finder module or the standalone XML reader, and recognizes archive member names from
both folder layouts. Builder 0.9.3 archives include the relocated
`spo_legal/representation/schema.py` and its package initializer. Older archives retain
their original `spo_legal/schema.py`; the loader selects the matching archived module
and creates the needed private package hierarchy, without importing a live schema.
New builder 0.9.4 archives hold the packet check at its current place,
`spo_legal/checks/inputs/packet.py`, instead of the removed `spo_legal/packets.py`;
the loader picks whichever one an archive holds. On 8 December a one-case batch was
initialized with 0.9.4 in a scratch copy and rebuilt a saved `theft_002` proposal into
the same packet (only the snapshot folder in `source.path` differs, same hash); an
existing 0.9.0 batch still refreshed. Filesystem access is redirected to this workspace; historical
packet/source references resolve through `data_preparation/paths.py`. It never requires
the retired live regex finder or replaces a batch archive.

`batch.py` still initializes a new batch. `progress.py prepare` creates one through
that initializer or reopens it; `progress.py refresh` updates statuses and totals.
Their roles and the extraction guide are unchanged. Coordinator revision 1.5 adjusts
paths. The 11 never-started `other_001` requests were updated with their original versions
preserved in one `01_inputs/request_paths_before_move.zip`; completed case contents,
progress tables, worker metadata and code ZIPs were not rewritten.

Packet export is step 4, `python scripts/data/04_export.py`. It copies eligible
packets into `data/nl_packets/<collection>/<dataset_id>/` with policy and review status
retained. See the [preparation guide](../../docs/DATA_PREPARATION.md).
