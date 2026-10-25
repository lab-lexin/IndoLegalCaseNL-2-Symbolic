# Sectionize the assigned XML judgments

```yaml
batch_csvs:
  - batches/corpus/01_theft/theft_001.csv
```

Prepare source-text packets by locating the whole legal-reasoning block, each
examined article/charge and its complete element discussions, including Ad 1.
Use line/column positions. An analysis that explicitly reuses earlier element
findings may contain substantive reasoning without newly written element discussions.

Run commands from the project root: the folder containing `spo_legal/` and
`data/indo-law-cleaned/`. CSV paths are relative to
`data/indo-law-cleaned/codex-luna-sectionizer/`; its `source_path` entries are relative
to `../../indo-law/dataset/`. Prefix shell commands with `rtk`.

Process only the listed CSVs, in their listed order. Finish and finalize one batch
before initializing the next. Check the lists for repeated CSVs or source paths
before starting; report duplicates and stop. Do not add CSVs or retry failed/skipped
cases. Keep their attempt records and exclude them from candidate packets.

## Initialize the batch

For the current listed CSV, run once:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/batch.py init --batch-csv "<batch_csv>"
```

Use the returned `batch_dir`. Initialization validates all CSV entries, saves common
inputs/code once, creates the row-ordered `cases.csv` and writes each case's complete
`request.txt`. Outputs use `outputs/<CSV-name>/run_001/`, then `run_002/` for a later
explicit run of that list. Case IDs and case folder names are the original XML
filename stems, not CSV row numbers. If initialization fails, report the error and stop.

## Assign one fresh worker per XML

Read the initialized `cases.csv`. For each case, read
`<batch_dir>/cases/<case-ID>/request.txt` and send that exact text as the worker task.
It already includes the assignment, builder command, full sectionizing guide and schema.

Use `gpt-6-luna`, `high` reasoning and `fork_turns="none"`, with up to three workers
at a time within available slots. If that model or fresh context is unavailable,
record the limitation and leave the affected case unassigned.

Update only the `workers` object in `batch.json`, keyed by case ID. Record the actual
`agent_id`, available `started_at_utc`/`finished_at_utc`, and any execution `error`.
Include reported model/settings only if actually available; common requested settings
are already saved. Preserve all other batch metadata. Use the JSON writer in
`data/indo-law-cleaned/codex-luna-sectionizer/scripts/build_packet.py` for atomic
updates, so workers cannot read a partial file.

Workers save their selection and invoke the builder once. Substantive source
observations belong in `selection.json` notes. A final status message does not need
a separate response file. If execution prevents a builder report, record its observed
error in the worker metadata. Continue independent cases when one fails.

## Finish the batch

Wait for every assigned worker, finish its execution metadata, then run:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/batch.py finalize --batch-dir "<batch_dir>"
```

Finalization records missing execution outcomes, reads the saved reports and updates
the row-ordered results CSV and batch totals. Retain one attempt per row. Report the
batch directory and outcome counts. Candidate packets still require content review.
Continue with the next listed CSV after finalization. At the end, report the outcome
counts and output directory for each processed batch.
