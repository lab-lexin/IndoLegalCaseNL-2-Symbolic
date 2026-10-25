# Codex Luna sectionizer: XML to article/unsur packets

Status: instructions/coordinator revision 0.8, selection contract v4 and builder 0.7.0,
25 October 2026. Coordinate-based selection and reasoning-only analysis support are
implemented but have not been run. Retained batches keep their original results.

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

To use this list, set `batch_csv: batches/development_100.csv` in the coordinator task.
The original 15-case list and the prompt's current default are unchanged.

## Corpus collection batches

The audit summary provides category counts; its `xml_quality.csv` supplies the actual
source paths. [scripts/make_batches.py](scripts/make_batches.py) reads that row table
and writes a frozen collection plan under [batches/corpus/](batches/corpus/manifest.json):

| Order | Supplied category pool | Files | CSV batches |
| --- | --- | --- | --- |
| 1 | `pencurian` | 2,398 | Random first 1,000, then remaining 1,398 |
| 2 | Other known `meta_sub_klasifikasi` values | 18,165 | 18 batches of 1,000, then 165 |
| 3 | `tidak-diketahui` | 2,067 | 1,000, 1,000, then 67 |

The full plan contains 24 one-column CSVs and one `manifest.json`. The manifest records
the audit fingerprint, generator version/fingerprint, Python version, seed, exclusion
rules and each batch's category counts. It lists stages and batches in execution order.
Every eligible source appears exactly once. The current plan includes the development
100; this is coverage planning, not a claim that those cases need another run.

To generate the default plan from the project root:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/make_batches.py
```

Defaults are seed `20261025`, batch size `1000`, category column
`meta_sub_klasifikasi`, and the retained audit CSV. `--audit`, `--seed`, `--batch-size`
and `--theft-first-size` make those choices explicit. Theft intentionally has a
first batch and one remainder batch; the remainder can exceed the normal batch size.
The other stages never exceed `--batch-size`.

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

For the first theft batch, the coordinator setting is:

```text
batch_csv: batches/corpus/01_theft/theft_001.csv
```

Process one CSV at a time using the normal coordinator. Review its mechanical failures
and candidate boundaries, then retain usable packets with their recorded source and
generation version. Improvements do not automatically invalidate all earlier packets:
revisit affected cases when a changed rule or representation requires it. Each run
keeps its own evidence; the planner does not merge or accept dataset records.

These collection batches are not train/validation/test splits. Final assembly should
use source judgment identity, not batch-local IDs such as `case_0001`, and keep all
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
experiment's `outputs/`; otherwise the script uses a short UTC timestamp.

Initialization saves common inputs/code once and creates each complete `request.txt`.
The coordinator sends that exact request to a fresh Luna worker. The worker saves
`selection.json` and runs:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/codex-luna-sectionizer/scripts/build_packet.py --batch-dir "<batch-dir>" --case-id case_0001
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
<batch>/
  01_inputs/
    development_15.csv       exact assignment list
    coordinator_prompt.md   frozen coordinator prompt file
    selection.schema.json   one machine-readable schema
    code.zip                actual builder and dependencies, saved once
  batch.json                common settings, code fingerprint, workers and totals
  cases.csv                 row-ordered results and counts
  cases/case_0001/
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
invalidate saved coordinates; it does not establish a correct selection. XML bytes stay
shared across runs in `source_snapshots/`, one copy per fingerprint.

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

No builder/batch execution, automated tests or new model calls accompanied this update.
A fresh development run and content review remain separate. Candidates are not
automatically accepted into the research dataset.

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
