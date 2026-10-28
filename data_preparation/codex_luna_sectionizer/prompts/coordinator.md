# Sectionize the assigned XML judgments

Coordinator instructions revision: 1.5.

```yaml
batch_csvs:
  - batches/corpus/01_theft/theft_001.csv
  - batches/corpus/01_theft/theft_002.csv
  - batches/corpus/01_theft/theft_003.csv
  - batches/corpus/02_other_known/other_001.csv
  - batches/corpus/01_theft/theft_004.csv
```

Process every remaining case in these CSVs, in order, until all listed batches are
complete. A batch is complete when its `cases.csv` has no `not_run` or `running` rows
and all its assigned workers have finished.

Prepare source-text packets covering the court's legal-reasoning block, each examined
article/charge and its complete element discussions, including Ad 1. Each saved worker
request contains the full extraction instructions and selection schema.

Run commands from the project root, containing `spo_legal/` and `data_preparation/`.
CSV paths are relative to `data_preparation/codex_luna_sectionizer/`; source paths
are relative to `../../indo-law/dataset/`. Check the listed CSVs for duplicate CSVs
or source paths before processing.

## Open or continue the batch

For each listed CSV, run:

```powershell
python -B -X utf8 data_preparation/codex_luna_sectionizer/scripts/progress.py prepare --batch-csv "<batch_csv>"
```

Use the exact returned `batch_dir` for every subsequent command and helper, resolving
relative paths from the project root. `prepare` reopens an existing batch in place.
Read its live `cases.csv`; only `not_run` rows are eligible for assignment. Retain
the recorded `succeeded`, `failed` and `skipped` outcomes.

For existing `running` rows, check their recorded worker IDs. Collect active workers'
results; if a worker is confirmed ended without a report, record its finish/error
and refresh progress. Leave unresolved worker assignments intact.

## Process every eligible case

For each `not_run` row in CSV order, read
`<batch_dir>/cases/<case-ID>/request.txt` and send that exact text to one fresh
`gpt-6-luna` worker with `high` reasoning and `fork_turns="none"`.

Use up to three workers concurrently within available slots. As each worker finishes,
save its result and assign the next eligible case. Repeat through every row, then
continue with the next listed CSV. Check actual worker completion before reusing
capacity; a builder report may be saved before its worker finishes.

Workers save `selection.json` and invoke their assigned builder once, including for
a skip. Their saved request specifies the task and builder command.

Record actual worker IDs, observed UTC start/finish times and execution errors in
`batch.json.workers`, preserving the other metadata. Import `frozen_runtime` from
`data_preparation/codex_luna_sectionizer/scripts/` and obtain the archived builder
with `frozen_runtime.load_batch(Path(batch_dir).resolve())[0]`. Use its `write_json`
for atomic metadata updates. Existing batches keep their original code archive.

Refresh progress after recording launches and completions:

```powershell
python -B -X utf8 data_preparation/codex_luna_sectionizer/scripts/progress.py refresh --batch-dir "<batch_dir>"
```

If a launch is rejected because worker threads are occupied, wait for active workers
to finish and continue assigning when capacity is available. A rejected launch with
no worker created leaves its case `not_run`. A failure of one case leaves the other
eligible cases available for processing.

## Finish the assigned batches

After processing all rows and collecting all assigned workers, refresh the batch and
proceed to the next listed CSV. When every listed batch is complete, report each
batch's directory and outcome counts. `succeeded` means a mechanically valid candidate
pending content review.

If the user requests a pause or an actual execution failure prevents further work,
save available results and refresh progress. Report the exact failure and remaining
counts. A launch failure that persists after active workers finish can require a new
coordinator session; the existing batch remains resumable.
