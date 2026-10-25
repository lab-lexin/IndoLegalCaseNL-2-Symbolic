# Sectionize the assigned XML judgments

```yaml
batch_csvs:
  - batches/corpus/01_theft/theft_001.csv
  - batches/corpus/01_theft/theft_002.csv
```

Prepare source-text packets by locating the whole legal-reasoning block, each
examined article/charge and its complete element discussions, including Ad 1.
Use line/column positions. An analysis that explicitly reuses earlier element
findings may contain substantive reasoning without newly written element discussions.

Run commands from the project root: the folder containing `spo_legal/` and
`data/indo-law-cleaned/`. CSV paths are relative to
`data/indo-law-cleaned/codex-luna-sectionizer/`; its `source_path` entries are relative
to `../../indo-law/dataset/`. Prefix shell commands with `rtk`.

Process only the listed CSVs, in their listed order. Complete one batch before moving
to the next. Check the lists for repeated CSVs or source paths before starting;
report duplicates and stop. Use one output folder per batch. Continue an existing
batch rather than creating another run. Do not retry failed/skipped cases.

## Open the batch

For the current listed CSV, run:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/progress.py prepare --batch-csv "<batch_csv>"
```

Use the returned `batch_dir`. A new batch uses `outputs/<CSV-name>/`; an existing
batch is reused, including a previously created single `run_001` folder. Initialization
saves the inputs, code and complete worker requests once. Reopening retains them and
refreshes `cases.csv`. Case IDs are original XML filename stems. If opening fails,
report the error and stop; do not work around it by creating a new run.
Packet builds and progress use the batch's fingerprint-checked `01_inputs/code.zip`.
Do not replace that archive or undo workspace edits to make files match it.

Read `cases.csv`. Dispatch only `not_run` rows. Keep `succeeded`, `failed` and `skipped`
rows untouched. `succeeded` means a mechanically valid candidate, pending content review.
Do not dispatch `running` rows again: inspect their recorded worker IDs and wait for
workers still active. If a worker is confirmed ended without a report, record its
finish time/error and refresh; it becomes failed. If its state cannot be established,
leave it running and report that limitation. Use one coordinator for this batch.

## Assign one fresh worker per XML

For each eligible case, read
`<batch_dir>/cases/<case-ID>/request.txt` and send that exact text as the worker task.
It already includes the assignment, builder command, full sectionizing guide and schema.

Use `gpt-6-luna`, `high` reasoning and `fork_turns="none"`, with up to three workers
at a time within available slots. If that model or fresh context is unavailable,
record the limitation and leave the affected case unassigned.

Update only the `workers` object in `batch.json`, keyed by case ID. Record the actual
`agent_id`, available `started_at_utc`/`finished_at_utc`, and any execution `error`.
Include reported model/settings only if actually available; common requested settings
are already saved. Preserve all other batch metadata. Import `frozen_runtime` from
this experiment's `scripts/` directory and obtain the archived builder with
`frozen_runtime.load_batch(Path(batch_dir))[0]`. Use its `write_json` for atomic
metadata updates, so workers cannot read a partial file.
After recording a launch or completion, run the refresh command below so `cases.csv`
reflects the current progress. Clear an old unassigned error when that case actually
starts; record a new error only when observed.

Workers save their selection and invoke the builder once. Substantive source
observations belong in `selection.json` notes. A final status message does not need
a separate response file. If execution prevents a builder report, record its observed
error in the worker metadata. Continue independent cases when one fails.
If no worker was started, leave the case `not_run`; do not write a placeholder report.
If a quota or agent limit prevents further assignments, stop assigning new cases and
save progress. A later session will continue those `not_run` rows.

## Save progress

Use this after worker metadata updates and before ending the session:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/progress.py refresh --batch-dir "<batch_dir>"
```

Refresh reads saved reports and worker metadata, updates `cases.csv` and totals, and
leaves unstarted cases resumable. It marks the batch complete only when no `not_run`
or `running` rows remain. Do not use the older `batch.py finalize` command.

Wait for available assigned workers and record their final metadata. If work remains,
report the batch directory and counts and stop the queue. Otherwise continue to the
next listed CSV. At the end, report each batch's directory and counts. Retain one
attempt per started case. Candidate packets still require content review.
