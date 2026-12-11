# Step 3: Luna sectionizing

For every decision, a model proposes where the judicial reasoning is: the outer
reasoning block, each examined charge or article, and each element discussion
(including Ad 1). Python then copies the exact text and checks the structure. The
result is one candidate packet per decision.

This is the only data step that is not code, so it cannot be rerun with the same
result. There are two ways to get its outputs.

## Use the published outputs (reproduces our data)

`python scripts/fetch_data.py data` puts the published Luna outputs at these paths,
relative to the project root:

```text
data_preparation/codex_luna_sectionizer/outputs/theft_001/ ... theft_010/
data_preparation/codex_luna_sectionizer/source_snapshots/
```

Then run `python scripts/data/run_all.py`. Step 3 checks that the ten batches are
there and finished, and the export continues from them.

## Run Luna again (a new dataset)

Luna runs inside a Codex session, with workers requested as `gpt-6-luna` at high
reasoning effort; see `data_preparation/codex_luna_sectionizer/CODEX_ENVIRONMENT.md`.
A new run gives different packets, and so a different split.

1. Remove or move the published `outputs/theft_*` folders.
2. Put the batch lists from step 2 (`batches/corpus/01_theft/theft_001.csv` to
   `theft_010.csv`) in the `batch_csvs` list at the top of
   `data_preparation/codex_luna_sectionizer/prompts/coordinator.md`, and give that
   prompt to a fresh Codex session opened at the project root. The coordinator
   prepares each batch, gives one decision to each fresh worker (at most three at
   once) and records progress with these commands (the CSV path is relative to the
   Luna folder):

   ```text
   python data_preparation/codex_luna_sectionizer/scripts/progress.py prepare --batch-csv batches/corpus/01_theft/theft_001.csv
   python data_preparation/codex_luna_sectionizer/scripts/progress.py refresh --batch-dir data_preparation/codex_luna_sectionizer/outputs/theft_001
   ```

   The corpus location comes from `configs/data/corpus.json`.
3. When every batch has no `running` or `not_run` case, run
   `python scripts/data/run_all.py` again.

Our batch `theft_001` sits in `outputs/theft_001/run_001/`, because of an older
layout; `configs/data/theft_export.json` names that folder. A new run writes
`outputs/theft_001/` directly, so change that line to match.

## What each batch folder holds

```text
outputs/theft_001/
  01_inputs/          the frozen batch list, the coordinator prompt, the selection
                      schema and code.zip (the exact builder code used)
  batch.json          settings, worker records and totals
  cases.csv           one row per decision: succeeded, failed or skipped
  cases/<XML-ID>/     request.txt, selection.json (the model's proposal),
                      report.json (the checks) and packet.json (when valid)
```

The export keeps only `succeeded` cases with a valid packet and a recorded worker
finish time. In our data, 20 succeeded cases have no recorded finish time (the
coordinator did not write it), so the export leaves them out with the reason
`worker_not_finished`. A rerun from our outputs leaves out the same 20.
