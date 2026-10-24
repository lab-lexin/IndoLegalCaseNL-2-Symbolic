# Sectionize the assigned XML judgments

```text
batch_csv: batches/development_15.csv
```

Prepare one continuous legal-reasoning packet for every XML listed in this CSV,
including Ad 1 through the final element conclusion, before the final overall conclusion.

Paths:

- Project root: the directory containing `spo_legal/` and `data/indo-law-cleaned/`.
- Experiment root: `data/indo-law-cleaned/codex-luna-sectionizer/` inside the project.
- CSV path: relative to the experiment root.
- Each `source_path` in the CSV: relative to `../../indo-law/dataset/` from the project root.

Run shell commands from the project root, prefixed with `rtk`.

## Coordinate the batch

1. Read the CSV with a CSV parser. Require one column, `source_path`, with unique,
   nonempty XML paths. Resolve each path exactly inside the corpus directory.
   If an entry is invalid or missing, report its row and stop before starting workers.
2. Create a new `outputs/<YYYYMMDDTHHMMSSZ>/` under the experiment root, using UTC.
   Copy the CSV, this prompt, `SECTIONIZING.md` and `config/selection.schema.json` into
   its `01_inputs/` directory. Use these saved instructions throughout the batch.
3. Assign rows IDs `case_0001`, `case_0002`, and so on, in CSV order. For each,
   create `cases/<case-ID>/worker/` and reserve a new `cases/<case-ID>/build/` path.
4. Start a fresh `gpt-6-luna` subagent for each XML, with `high` reasoning and
   `fork_turns="none"`. Run up to three workers at a time within available slots.
   Build each worker's request from its assignment, the **Worker task** below,
   the full saved `SECTIONIZING.md`, and the full saved schema, verbatim and in that order.
   Its assignment contains its XML path, source-relative path, case ID, project root,
   saved instruction/schema paths, worker directory and build directory. Each worker
   handles exactly one XML.
5. Save the exact assigned task as `worker/request.txt` before spawning, and the
   returned message as `worker/response.txt`. Record assignments, agent IDs, requested
   model/settings, available execution metadata and start/end times in `batch.json`.
   Use `null` for unavailable metadata. If the requested model or fresh context is
   unavailable, record the limitation and mark affected rows `not_run`.

## Worker task

Apply the sectionizing instructions and schema included below to your assigned XML:
understand the court's reasoning first, then locate one continuous start-to-end range.
Save the selection as `<worker-directory>/selection.json`. The builder will copy the
source text from those locations into the candidate packet.

Invoke the existing builder once, including for `skip`, substituting assigned paths:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/build_packet.py --source "<XML>" --selection "<worker-directory>/selection.json" --packet-id "<case-ID>" --case-label "<source-relative-path>" --instructions "<saved-SECTIONIZING.md>" --selection-schema "<saved-selection.schema.json>" --request-file "<worker-directory>/request.txt" --output-dir "<build-directory>"
```

Let the builder create the build directory. Retain its result and report the case ID,
status, selection/report/packet paths, and any observed failure or skip reason.

## Finish the batch

Wait for the workers and record one outcome per input row. Continue independent
cases when one fails. Save `cases.csv` in original input order with columns:

```text
source_path,case_id,agent_thread_id,status,selection_path,report_path,packet_path,reason
```

Take statuses from saved builder reports: `candidate_needs_review`, `skipped`, or
`failed`. Record execution failures with the observed error and unassigned rows as
`not_run`. Use project-relative artifact paths and leave unavailable paths empty.
Retain one attempt per row. Complete `batch.json` with outcome counts, then report
the batch directory and totals. Candidate packets await separate content review.
