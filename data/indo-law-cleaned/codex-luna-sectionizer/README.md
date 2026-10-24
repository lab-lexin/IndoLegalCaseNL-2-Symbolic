# Codex Luna sectionizer: XML to source-text packet

Status: task instructions and coordinator prompt revision 0.5, 23 October 2026.
Builder 0.4.0 stores code snapshots in `code.zip`. Its continuous-range contract was
exercised with the Cirebon reference below. The obsolete failed Luna batch was removed
at the user's request. The current instructions are ready for a fresh 15-case run.
The existing finder, 15 manual packets and saved studies are unchanged. Experiment
instructions, schema, builder, future source snapshots and outputs live in this folder.
The builder reuses the phase's XML coordinate reader and the project's packet checker.

## Purpose and responsibilities

Prepare exact judicial passages for an NL-to-SR translation experiment. This stage
does not generate SR answers, determine legal correctness or assign experiment splits.

```text
Assigned XML + SECTIONIZING.md + selection schema
                  |
Fresh worker proposes one continuous reasoning range
                  |
Python resolves anchors, copies exact text and checks source integrity
                  |
Candidate packet + recorded checks
                  |
Separate source review -> dataset inclusion or exclusion
```

The worker decides where the discussion is. The builder decides whether its locations
resolve unambiguously and produces the existing packet format. Passing mechanical
checks leaves content review pending; it does not establish correct or complete selection.

## Start a CSV batch in Codex

Use [PROMPT.md](PROMPT.md) as the single task prompt for the coordinating Codex agent.
Its `batch_csv` setting points to [batches/development_15.csv](batches/development_15.csv).
That one-column CSV lists the current 15 development judgments in manifest order;
`source_path` values are exact paths relative to the external `indo-law/dataset/`
corpus root, not paths to the manually prepared packets. All 15 source files were
located and matched the included snapshots' byte hashes when this list was prepared.

For another batch, supply a CSV with the same header and change only `batch_csv` in
the prompt. The coordinator assigns a fresh Luna worker to each row. Each worker
locates its passages, saves a selection and invokes the existing builder. The
coordinator retains the assignments and combines their outcomes into a batch CSV.
Each new batch gets its own short timestamped output directory.
The worker's selection contains locations only. Python records source and artifact fingerprints
automatically; hashes are not part of the worker's selection JSON.

## Task inputs

[SECTIONIZING.md](SECTIONIZING.md) is the dedicated method: reading the XML,
recognizing the complete legal-reasoning block, locating its beginning and final
element ending, recording source locations and handling uncertainty. It contains no
project history, research references or batch usage notes.

The coordinator includes that file and the selection schema in full in each worker's
saved request. The worker receives its own assignment and the task instructions.
This README remains documentation for a human reader.

Revision 0.5 selects one continuous block, including the introduction, element lists,
Ad 1 and every examined charge through the final element conclusion. Intermediate
charge findings and transitions stay inside it; the final overall offence conclusion
and subsequent matters stay outside. The worker supplies one `passage` range under
`packet-selection-v2`. It cannot choose a list of disconnected element snippets.

The output packet keeps the existing `packet_id`, `case_id`, `case_label`, `source`,
`passages`, `context` and `selection` structure. Python expands the single range into
exact per-line passages. Blank lines and XML markup may be absent from that list;
text inside the selected range is not selectively dropped. The 15 older manual
packets retain their previous scope excluding the first element; they are not
full-coverage references for this new scope.

## Cirebon coverage reference

The user-supplied XML `00136d1554e18c63256deac42aad0c58.xml`, PN Cirebon
158/Pid.B/2019, illustrates the current target. The
[manual selection](examples/cirebon_full_reasoning.selection.json) starts at line 217
and includes line 295. It retains both primary and subsidiary Ad 1 discussions and
the rejected-primary transition at line 257. Line 295 concludes the final element;
line 296 is the final overall conclusion and is excluded.

The [built packet](outputs/full_reasoning_example/20261023T102045Z/cases/case_0001/build/03_candidate/packet.json)
contains 79 consecutive source passages, lines 217-295. Its
[report](outputs/full_reasoning_example/20261023T102045Z/cases/case_0001/build/02_checks/report.json)
records valid source-copy checks. The build used a manually supplied selection, with
no agent or API call and no automated test suite. All four source-code snapshots in
the ZIP match their recorded hashes. This is a concrete development reference, not
an independent gold annotation or a new model-quality result.

## Build a candidate from a saved selection

The builder uses Python 3.10+ and the standard library. Run from the project root:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/build_packet.py --source "path/to/assigned.xml" --selection "path/to/selection.json" --packet-id example_substantive --case-label "Source judgment label" --output-dir data/indo-law-cleaned/codex-luna-sectionizer/outputs/example
```

An external source directory can be supplied explicitly. Sources are archived by byte
hash under `data/indo-law-cleaned/codex-luna-sectionizer/source_snapshots/`; existing snapshots must match.
No source normalization is performed. Existing output directories are refused.

Optional `--scope` records the declared selection scope. `--request-file` preserves the
actual worker request, and `--execution-record` preserves a caller-supplied JSON object
with these fields: `model_requested` (required), `model_reported`, `reasoning_effort`,
`agent_thread_id`, `started_at`, `finished_at`, `codex_version` and `context_policy`.
Use strings or `null` for unavailable optional information. The builder does not verify
that a claimed model/session actually produced the selection. Missing request/execution
records remain explicitly unrecorded. The coordinator prompt supplies the request and
records execution metadata separately in the batch's `batch.json`.

`--instructions` and `--selection-schema` select the saved batch copies of the task
instructions and schema. Their defaults are `SECTIONIZING.md` and
`config/selection.schema.json` in this experiment. The builder archives those exact
files as `01_inputs/SECTIONIZING.md` and `01_inputs/selection.schema.json`.
`--selection-method manual` labels a manually prepared reference; workers use the
default `agent_proposal`. Source-code files are archived inside `01_inputs/code.zip`
with their project-relative names, avoiding deep directory trees on Windows. New
coordinator batches use a short timestamp directly under `outputs/`.

The saved layout is:

```text
<output>/
  01_inputs/       selection, SECTIONIZING.md, schema, code.zip, optional request/record
  02_checks/      report.json, including resolved source evidence and pending review
  03_candidate/   packet.json when mechanical checks pass and decision is select
  cases.csv       one case record, suitable for later batch aggregation
  run.json        input/code hashes, versions, scope and execution provenance status
```

Packet objects retain the existing `source`, `passages`, `context` and `selection`
format. Text is split into exact per-line and XML-section slices with stable IDs.
Headings sharing a line stay within that line's passage. Only XML markup and whitespace at slice edges are
omitted; original wording inside every slice is unchanged. Ambiguous anchors, reversed
or overlapping targets and unsupported inline markup cause failure.

A valid `skip` saves its reason without a packet. Failed builds retain their selection
and error report without a packet. Neither is a finding that the judgment lacks reasoning.
Every outcome remains visible in `cases.csv`. No model retry or content correction
is performed by the builder.

## Review and reproducibility boundary

Review completeness, article association and source-native element divisions separately
from source-copy integrity. No current code automatically accepts candidates into the
research dataset. A different model can assist review but does not prove correctness.

The configured batch lists the existing 15 development judgments. Five repeated fresh-worker
runs to inspect variation remain proposed. Existing manual selections are comparison
material, not independent gold. The fresh source audit, quality thresholds, production batch,
split allocation and reviewer workflow remain separate work items.

Saved XML bytes, selection, scope, packet ID/label and builder version determine the
candidate packet. Dates and execution metadata are recorded separately. Rebuilding
from those fixed inputs should preserve packet content; repeating a model's selection
can differ. A seed or fresh session is not a guarantee of identical model output.

Before production, freeze the task instructions, schema and code; record all attempts and corrections;
set the audit requirements before seeing audit results; and keep judgments and duplicate
versions in one split. Inspect samples of both candidates and skipped cases. Report
review provenance, errors and exclusions rather than treating a mechanical pass as
semantic accuracy. Keep current development sources outside later held-out evaluation.

## Research references

Komisi Yudisial Republik Indonesia (2024). *Memotret Pertimbangan Putusan Hakim dari
Berbagai Perspektif*. ISBN 978-623-89148-1-4.
[Publication](https://komisiyudisial.go.id/frontend/publication_detail/95/memotret-pertimbangan-putusan-hakim-dari-berbagai-perspektif).
Its account of factual reasons and legal grounds informs the operational reading
definition; the extraction scope and procedure are this project's adaptation.

Gebru, T., Morgenstern, J., Vecchione, B., Vaughan, J. W., Wallach, H., Daume III, H.,
and Crawford, K. (2021). *Datasheets for Datasets*. Communications of the ACM, 64(12),
86-92. [DOI](https://doi.org/10.1145/3458723).

Ding, B., Qin, C., Liu, L., Chia, Y. K., Li, B., Joty, S., and Bing, L. (2023).
*Is GPT-3 a Good Data Annotator?* ACL, 11173-11195.
[Paper](https://aclanthology.org/2023.acl-long.626/).

These motivate transparent documentation and separately evaluated model-assisted
annotation. They do not establish the accuracy of this packet-preparation procedure.
