# Codex Luna sectionizer: XML to article/unsur packets

Status: coordinator revision 0.9, sectionizing instructions revision 0.8, selection
contract v4 and builder 0.8.0, 25 October 2026. The coordinate-based development run
produced 99 candidates and one skip with builder 0.7.0. Builder 0.8.0 changes naming
and output organization; those changes have not been used for a worker run.

## Objective and flow

Select exact judicial reasoning for NL-to-SR translation:

```text
XML -> outer reasoning block -> examined article/charge analyses
    -> complete element discussions, including Ad 1 -> packet + mechanical report
```

End before the final overall offence/charge conclusion. A missing separate element
conclusion stays missing. Preserve combined elements and intermediate charge rejection.
The worker calculates line/column locations; Python resolves them and copies exact text.
Content review still determines whether the locations are appropriate.

## Files to maintain

| File | Responsibility |
| --- | --- |
| [PROMPT.md](PROMPT.md) | Coordinator task: initialize, assign fresh workers, record execution and finalize |
| [SECTIONIZING.md](SECTIONIZING.md) | How to recognize and divide the court's actual reasoning |
| [config/selection.schema.json](config/selection.schema.json) | Worker selection format |
| [scripts/batch.py](scripts/batch.py) | Validate the CSV, save common inputs, generate worker requests and aggregate reports |
| [scripts/build_packet.py](scripts/build_packet.py) | Resolve one selection, copy source text and write one report/packet |
| [scripts/make_batches.py](scripts/make_batches.py) | Make reproducible collection CSVs from the audit, without running workers |
| [batches/development_15.csv](batches/development_15.csv) | Original 15-case list, one `source_path` column |
| [batches/development_100.csv](batches/development_100.csv) | Original 15, 75 additional theft cases and 10 additional non-theft cases |
| [examples/cirebon_full_reasoning.selection.json](examples/cirebon_full_reasoning.selection.json) | Manual nested-selection example, not independent gold |

The editable guide stays in the codebase. Its full text and the full schema enter
every worker request; no separate per-case guide/schema copies are needed.
This README is for readers, not a worker task input.

## The 100-case development list

`development_100.csv` preserves the original 15 rows and their order. Rows 16-90 add
75 theft cases, including the existing Cirebon manual reference at row 16. Rows 91-100
add one case each for penipuan, penggelapan, penganiayaan, pemalsuan, perjudian,
penadahan, pemerasan/pengancaman, pembunuhan, narkotika and lalu lintas. The original
15 already include four non-theft cases, so the expanded list has 86 theft and 14
non-theft cases in total, based on their substantive subjects rather than XML labels.

After the fixed original/reference cases, additions were drawn from source-path-sorted
audit category pools shuffled with Python `random.Random(20261025)`, in the category
order above with theft first. Source bytes were matched against the audit, and XML
text was checked for judicial article/element-discussion evidence supporting the
requested category. Ambiguous candidates were passed over. This is a development
selection, not a representative sample or reviewed extraction benchmark. It does not
depend on the old finder's section boundaries. Full span selection still belongs to
the workers and later content review; keep these judgments outside held-out evaluation.

To use this list, put `batches/development_100.csv` in the coordinator's `batch_csvs`
list. The 15-case and 100-case development CSVs remain unchanged.

## Corpus collection batches

The audit summary provides category counts; its `xml_quality.csv` supplies the actual
source paths. [scripts/make_batches.py](scripts/make_batches.py) reads that row table
and writes a frozen collection plan under [batches/corpus/](batches/corpus/manifest.json):

| Order | Supplied category pool | Files | CSV batches |
| --- | --- | --- | --- |
| 1 | `pencurian` | 2,398 | 9 batches of 250, then 148 |
| 2 | Other known `meta_sub_klasifikasi` values | 18,165 | 72 batches of 250, then 165 |
| 3 | `tidak-diketahui` | 2,067 | 8 batches of 250, then 67 |

The full plan contains 92 one-column CSVs and one `manifest.json`. The manifest records
the audit fingerprint, generator version/fingerprint, Python version, seed, exclusion
rules and each batch's category counts. It lists stages and batches in execution order.
Every eligible source appears exactly once. The current plan includes the development
100; this is coverage planning, not a claim that those cases need another run.

To generate the default plan from the project root:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/make_batches.py
```

Defaults are seed `20261025`, batch size `250`, category column
`meta_sub_klasifikasi`, and the retained audit CSV. `--audit`, `--seed`, `--batch-size`
make those choices explicit. Every stage uses batches of at most `--batch-size`.
The unused initial 1,000-case collection plan was replaced before collection began.

For other known categories, source paths are sorted, each category pool is shuffled,
and cases are drawn without replacement. For a batch of B from N remaining cases,
category c first receives `floor(B * remaining_c / N)` slots. Largest fractional
remainders fill the remaining slots, with alphabetical category names breaking ties.
Batch rows are then shuffled. All stages use one seeded Python random generator.
Rare categories need not appear in every batch; all their cases are covered by the end.

Unknown, missing and blank category labels are deferred. `lain-lain` remains a known
category; labels and spelling variants are otherwise kept as supplied. The planner
uses parsed audit rows without filtering on section quality, articles or model results.
Metadata categories are scheduling strata, not independently verified offence labels.
Some actual theft cases can therefore appear in later stages under incorrect metadata.

An optional `--exclude-csv batches/development_100.csv` excludes those listed sources
from the queue. Exclusions are explicit, recorded and deduplicated across repeated
`--exclude-csv` arguments; they do not mean the excluded packets passed review. Choose
a different `--output-dir` under `batches/` when generating a different plan. Existing
plans are not overwritten or reshuffled as prompts evolve.

The coordinator accepts an ordered list of CSVs. For example, this schedules 500 cases:

```yaml
batch_csvs:
  - batches/corpus/01_theft/theft_001.csv
  - batches/corpus/01_theft/theft_002.csv
```

One entry schedules 250 cases; four full CSVs schedule 1,000. The coordinator completes
and finalizes each list before starting the next. Lists in one queue must not repeat
a source. Each batch keeps its own outputs; no merged CSV or extra queue file is needed.
Failed and skipped items stay outside candidate packets, with their attempt records
retained and no automatic retries. Review candidate boundaries, then retain usable
packets with their recorded source and generation version.
Improvements do not automatically invalidate all earlier packets:
revisit affected cases when a changed rule or representation requires it. Each run
keeps its own evidence; the planner does not merge or accept dataset records.

These collection batches are not train/validation/test splits. Final assembly should
use the original XML identity, and keep all
articles/elements from a judgment in the same split. Reserve held-out judgments before
using them to refine extraction or translation; development cases stay outside held-out
evaluation. Split allocation and reviewed-dataset export remain separate work.

## Run a batch

Use `PROMPT.md` in the coordinating Codex session. Initialization is:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/batch.py init --batch-csv batches/development_15.csv
```

CSV paths are relative to this experiment. Source entries are relative to the corpus
root, defaulting to `../../indo-law/dataset/` from the project root. `--corpus-root`
accepts another explicit corpus. Missing, duplicate or escaping XML paths fail before
a batch is created. `--output-dir` optionally selects a new directory under this
experiment's `outputs/`. The default is `outputs/<CSV-name>/run_001/`, increasing the
run number when that list is explicitly run again. Timestamps stay in metadata.
Use distinct CSV filenames for distinct collection lists.

Initialization saves common inputs/code once and creates each complete `request.txt`.
The coordinator sends that exact request to a fresh Luna worker. The worker saves
`selection.json` and runs:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/build_packet.py --batch-dir "<batch-dir>" --case-id "<XML-ID>"
```

The builder reads the frozen CSV assignment and schema. It writes only `report.json`
and, for a valid select decision, `packet.json`. Existing reports/packets prevent
overwriting that attempt. `--selection-method manual` labels a supplied manual
selection; the default is `agent_proposal`.

After workers finish:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/batch.py finalize --batch-dir "<batch-dir>"
```

Finalization updates the results CSV and totals. Missing builder reports become
explicit execution failures or `not_run`, based on recorded worker metadata.
No selection retry or content repair is performed automatically.

## Output layout

```text
outputs/theft_001/run_001/
  01_inputs/
    theft_001.csv            exact assignment list
    coordinator_prompt.md   frozen coordinator prompt file
    selection.schema.json   one machine-readable schema
    code.zip                actual builder and dependencies, saved once
  batch.json                common settings, code fingerprint, workers and totals
  cases.csv                 row-ordered results and counts
  cases/<XML-ID>/
    request.txt             exact task, including guide and schema
    selection.json          proposed spans, labels and source observations
    report.json             checks, errors, counts and builder timing
    packet.json             candidate, when valid
```

There are no per-case input copies, code archives, CSVs or separate run records.
The selection is the substantive worker output. Observations belong in its `notes`;
execution problems go into worker metadata/report. A final message repeating status
and paths does not get another response file.

`batch.json` records common requested settings once. Its `workers` entries hold
actual agent IDs, available times and execution errors, without copying the results
CSV. Reported model metadata is included only when available.
Case folders, CSV case IDs and packet IDs now use the original XML filename stem.
CSV row order remains unchanged. Earlier saved runs retain their original names,
paths and records; they are not rewritten to match the new layout.

A report retains mechanical validity and pending content review separately. Successful
reports include slice/count information. Failures retain errors and source information
when available. Resolved coordinates already live in the packet. Boilerplate lists,
duplicate input/code hashes and empty execution flags are omitted.

## Packet and validation

The packet keeps the existing `source`, `passages`, `context`, `analyses` and
`selection` interface. Reasoning targets include complete element headings and
substantive reasoning outside elements. Routine setup becomes context. The index
records each article/charge and its elements by source span and passage references.

Text is stored once. Each slice retains its original XML tag and exact coordinates.
Two elements on one line become separate fragments such as `p115_1` and `p115_2`.
Lines are 1-based; Unicode columns are 0-based and end-exclusive. Sequential IDs record
discussion order; the heading retains the source's own numbering.

Selection v4 uses `start` and `end` objects with `line` and `column`; no boundary quotes
are required or accepted. Start is the first included character and end is immediately
after the last included character on the final included line. Columns count original
decoded XML characters, including indentation, rather than bytes or visual positions.
For a full final line use its character length, not column 0 of the following line.

Workers calculate positions with Python and inspect every resolved span before the
single builder call. Repeated wording is allowed because a column identifies one
occurrence. In case_0035, `ad` occurs at columns 20 and 93 on line 128; selecting column
93 addresses the heading without a unique quote.

An analysis may have `elements: []` when its substantive `reasoning` supplies the
actual analysis, including explicit adoption of earlier element findings. At least
one of those arrays must be nonempty. Do not invent element discussions or duplicate
earlier source paragraphs to satisfy a container rule.

`charge` is retained. A label such as `dakwaan tunggal` may describe
`dakwaan yang disusun secara tunggal`. Article and heading labels are also descriptive:
their accuracy matters, but verbatim matching is not a build condition. Extracted text
must still equal the original source slices.

The builder checks JSON structure, coordinate bounds, nonempty forward ranges, nesting,
order, nonoverlap, nonempty analyses, source fingerprints and copied slices. Article
association, completeness and correct element boundaries remain content-review questions.
Old quote-based selections require their original code/schema or explicit conversion;
the current builder does not silently reinterpret them.

The translation pipeline is unchanged. Its projection reads passage/context IDs and
text, including original headings; it does not yet consume `analyses` explicitly.
The SR schema and model-call arrangement remain the existing mechanisms.

## Source and code fingerprints

A SHA-256 fingerprint identifies exact bytes. It detects changed source text that could
invalidate saved coordinates; it does not establish a correct selection. New XML copies
keep their original names in `source_snapshots/<XML-ID>.xml` and are shared across runs.
The SHA remains metadata, rather than becoming the filename. An existing named copy
must have identical bytes; changed content is rejected instead of being overwritten.
Older hash-named copies remain because historical packets reference those paths.

One code archive and its fingerprint are saved per batch. Before building or finalizing,
the scripts check that executing code still matches that archive. Keeping the archive
permits exact recovery even when code was uncommitted; a fingerprint alone cannot
reconstruct files. Repeated per-case archives are unnecessary.

## Retained evidence and next verification

The [earlier full-block batch](outputs/20261023T103942Z/cases.csv) uses selection v2.
The [nested batch](outputs/20261024T153955Z/cases.csv) uses v3 and the older output
layout: 14 candidates and one charge-label rejection. Source review also found that
case_0015 included the final overall conclusion at line 268. Those saved results are
unchanged; relaxing label validation does not retroactively make a failed row pass.

The [100-case compact batch](outputs/20261024T191653Z/cases.csv) used v3/builder 0.6.0:
92 candidates and eight failures. Six failures had quotes differing from the source,
one had a repeated quote, and one supplied an empty element array because the later
analysis adopted earlier findings. These motivate v4; they are not rerun results.

The Cirebon example selects lines 217-295: primary analysis 218-257, subsidiary
258-295, five actual discussions each. It keeps intermediate reasoning at 257 and
starts subsidiary Ad 1 within 264. Final overall line 296 is excluded. It remains
a manual development selection. Its 28 boundary coordinates were calculated from
the original XML; it has not been built with v4 and is not a model-quality result.

The [coordinate-based 100-case run](outputs/20261025T054723Z/cases.csv) used v4/builder
0.7.0: 99 candidates, one skip and no builder failures. All eight previous failed cases
became candidates. Read-only inspection matched 3,501 saved slices to their XML and
checked all 99 snapshots against the original files. These candidates contain 108
article analyses and 429 element discussions; their content review remains pending.

The skipped source, `93c53fdc3b9a432a49fdf9899adb235e.xml` (historical case_0057), opens
its analysis with Pasal 363 but later concludes under Pasal 365, without a confidently
identifiable separation. It also jumps from Ad 6 to Ad 8. Skipping retains uncertainty;
the missing number alone would not require inventing or rejecting an element discussion.
Its saved selection and report remain intact; it supplies no packet.

The naming/queue update has not been exercised in a new sectionizer run. The collection
CSV generation was run without workers. No automated tests or new model calls were made.
Candidates are not automatically accepted into the research dataset.

## Research references

Komisi Yudisial Republik Indonesia (2024). *Memotret Pertimbangan Putusan Hakim dari
Berbagai Perspektif*. ISBN 978-623-89148-1-4.
[Publication](https://komisiyudisial.go.id/frontend/publication_detail/95/memotret-pertimbangan-putusan-hakim-dari-berbagai-perspektif).

Gebru, T., et al. (2021). *Datasheets for Datasets*. Communications of the ACM, 64(12),
86-92. [DOI](https://doi.org/10.1145/3458723).

Ding, B., et al. (2023). *Is GPT-3 a Good Data Annotator?* ACL, 11173-11195.
[Paper](https://aclanthology.org/2023.acl-long.626/).

These inform transparent annotation and separate content review, not an accuracy
claim for this implementation.
