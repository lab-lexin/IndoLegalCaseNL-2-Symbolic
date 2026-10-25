# IndoLaw data preparation

Prepare traceable judicial text for the NL → SR experiment. Read the original XML
directly, preserve its text, and save an output for each preparation stage.

```text
Original XML
    ↓
01 Inventory source conditions
    ↓
02 Locate article-analysis blocks and their unsur discussions
    ↓
Source study and extraction refinement              retained baseline
    ↓
Codex Luna selection -> candidate packet            article/unsur hierarchy
    ↓
Content review, dataset inclusion and splits        later work
```

There is one current finder and one current configuration. Replace development
outputs in place; do not retain a new folder for every intermediate attempt.
The source corpus, audit baseline, and useful full-corpus discovery remain separate.
The audit and finder do not call a model. The separate
[codex-luna-sectionizer experiment](codex-luna-sectionizer/README.md) now contains
the worker guide, source-location schema and deterministic candidate builder.
Selection v4 uses line/column spans for the outer block, examined article/charge
analyses and their complete element discussions, including Ad 1. Reasoning becomes `passages`, routine
setup becomes `context`, and an `analyses` index links the hierarchy to exact slices.
Common inputs/code are now saved once per batch; compact cases contain request,
selection, report and valid candidate packet. `charge` stays as descriptive metadata
without a verbatim check. Analyses may supply substantive reasoning without new
element discussions. Its coordinate-based run produced 99 candidates, one skip and
no builder failures. Worker tasks use
assigned original XML independently of the regex index's coverage; the finder remains
a separate baseline.

## What we have

| Part | What it provides | Saved result |
| --- | --- | --- |
| XML audit | A per-file inventory of parseability, supplied metadata, section tags, text counts, and visible damage markers. No overall quality score. | [Baseline](outputs/01_xml_audit/20261020-baseline-v1/summary.json): 22,630 XML files parsed. |
| Reasoning finder | Source locations for candidate article analyses, actual element discussions, and article mentions across all XML sections. | [Development overview](outputs/02_reasoning_index/development/review.md): 29 sources, 32 candidate blocks, 103 element spans. |
| Earlier full-corpus discovery | A searchable inventory used to discover problems and select development sources. Its original rules have since been replaced. | [Discovery summary](outputs/02_reasoning_index/corpus_discovery/summary.json): 22,630 files, 20,272 with candidates. |
| Separate fixed-rule review | Source-first comparison on seven additional files, without changing the finder. | [Review](outputs/02_reasoning_index/review/review.md): one whole source usable as-is, four partial, two missed. |
| Random source study | Thirty original XMLs sampled independently of offence, tag flags and finder predictions; source observations explain the pipeline's design. | [Study](outputs/02_reasoning_index/source_study/review.md) and [single case table](outputs/02_reasoning_index/source_study/source_review.csv). |
| Source review | Concrete improvements, unresolved cases, and the evidence needed to continue. | [Source findings](outputs/02_reasoning_index/source_review.md). |
| Codex Luna sectionizer | Locate the whole block, articles and complete unsur discussions; retain setup as context and add a source-linked index. Content review remains pending. | [Experiment overview](codex-luna-sectionizer/README.md): coordinate pilot has 99 candidates and one skip; 250-case collection lists prepared. |

The current finder has not been run over the full corpus. The original 29 files
were used to refine it; they are not a held-out benchmark. Their development tables combine
the two latest saved batches without rerunning extraction. Their original run records
and artifact hashes are embedded in `development/run.json`. No accuracy is inferred
from processing success, candidate counts, or valid source coordinates.
The separate seven-file review found recurring format failures, so automatic packet
selection needs further refinement. The random 30-source study now provides broader
structural evidence and a fixed-rule comparison. There are now 79 inspected development
sources overall, including 12 additional candidates reviewed during manual packet
preparation on 2026-10-22 and the Cirebon full-reasoning reference from 2026-10-23;
none forms a held-out translation benchmark.

## Follow the code

| File | Responsibility |
| --- | --- |
| [scripts/audit_xml.py](scripts/audit_xml.py) | Read/hash XMLs, profile their conditions, and save the audit tables and summary. |
| [scripts/reasoning_candidates.py](scripts/reasoning_candidates.py) | Read source text with exact coordinates; recognise articles, analysis introductions, headings, and endings. |
| [scripts/index_reasoning.py](scripts/index_reasoning.py) | Verify inputs against the audit, run the finder, and write candidate tables and provenance. |
| [scripts/inspect_reasoning.py](scripts/inspect_reasoning.py) | Draw a random sample from audited raw XML, exclude previously inspected sources, and prepare its source-review table. No finder predictions determine selection. |
| [config/audit_v1.json](config/audit_v1.json) | Audit reference tags, metadata fields, and placeholder definitions. |
| [config/reasoning.json](config/reasoning.json) | Current introduction, context, heading, and boundary patterns. |
| [config/reasoning_development.json](config/reasoning_development.json) | All 79 inspected development source paths, with no expected answers or boundaries. |
| [codex-luna-sectionizer/](codex-luna-sectionizer/README.md) | All experiment-specific instructions, schema, builder and future source snapshots/outputs. |
| [codex-luna-sectionizer/scripts/make_batches.py](codex-luna-sectionizer/scripts/make_batches.py) | Generate frozen source CSVs from audit categories: theft first, proportional known categories next, unclassified last. No workers are started. |

## How the finder works

The finder searches the text of every XML section, including files that already have
`pertimbangan_hukum`. Existing tags are recorded as evidence; they do not restrict
the search. It locates article-analysis blocks directly, rather than reconstructing
the entire legal-reasoning section first.

1. **Read the source.** XML markup is masked for matching while original characters,
   line/column positions, and section membership remain available.
2. **Collect citations.** Recognise `pasal` plus its number, qualifiers such as `ayat`,
   `ke`, and `huruf`, and an explicit statute such as KUHP or a numbered/year UU.
   Citation text can wrap across lines. Missing or malformed details remain unresolved
   or flagged; the code does not repair the law from outside knowledge.
3. **Locate analysis introductions.** Combine judicial wording (`menimbang`,
   `majelis`, `hakim`) with an element introduction (`unsur ... sebagai berikut`,
   `unsur ... yaitu`, and observed abbreviated forms). Associate its stated legal
   basis. Explicit selection wording narrows the basis to the chosen clause.
   Marked continuations remain with the earlier analysis when compatible.
4. **Find the ending.** Use an overall element conclusion, an explicit decision not
   to examine remaining elements, a post-analysis transition, or a fallback at the
   next analysis/document end. Fallbacks require review. Later defence reasoning
   about elements can remain on the parent block.
5. **Divide the actual element discussions.** Recognise `Ad 1`, `Ad II`, `unsur ke 2`,
   written ordinals, and `tentang unsur`. Search by character position, so headings
   may share one physical line. Reject recognised conclusion references as headings.
   Unnumbered and combined discussions preserve their source form.

For example, Bondowoso's source explicitly introduces Pasal 362, discusses unsur
1–3, and states that subsequent elements need not be examined. The finder retains
that structure even though the reasoning is stored under `riwayat_tuntutan`.

One block can have a joint basis, such as `263 jo 55`. A citation occurring inside
the discussion does not automatically become a separately examined article.
No candidates means “not detected”; it does not establish absent judicial reasoning.

## Read the finder outputs

Each generated result folder contains:

| File | What one row/record means |
| --- | --- |
| `cases.csv` | One source file, including failures and files without candidates. |
| `reasoning_spans.csv` | One candidate analysis block, its candidate legal basis, boundaries, and review flags. |
| `element_spans.csv` | One detected element discussion inside a parent analysis. |
| `article_mentions.csv` | One citation occurrence: candidate basis, mention within analysis, or unclassified mention. |
| `review.md` | Readable generated overview of the candidate locations. It is not a manual evaluation. |
| `summary.json` | Totals, flags, candidate-basis counts, and supplied-category coverage. |
| `run.json` | Processing status, settings, selections, source/code hashes, and provenance. |

Join tables by `source_path` and local analysis/element IDs. CSVs use UTF-8 with BOM
for Excel; structured cells contain JSON. Saved source inspections live under
`inspection/`; the generated overview does not replace those source findings.

## Run the current finder

Python 3.10+ and the standard library are sufficient. Run from the project root:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/scripts/index_reasoning.py --source-dir "C:\path\to\XML-corpus"
```

The default selection is all 79 inspected development files. Each file must match its audit
byte hash. Results replace the generated files in `outputs/02_reasoning_index/development/`.
An existing destination must identify itself as this reasoning-index stage; its
directory is not recursively deleted. Source-review notes remain separate.

Use `--manifest`, `--config`, `--audit-dir`, or `--output-dir` for explicit overrides.
`--all-audited` instead selects every audited file and writes to `outputs/02_reasoning_index/corpus/`.
That is a full-corpus processing run, not part of the cleanup or a final case selection.
Its split remains unassigned. The earlier `corpus_discovery/` stays separate because
it used older rules.

## Source-first random development study

`inspect_reasoning.py --source-dir "C:\path\to\XML-corpus"` draws 30 files without
replacement from sorted audit paths, excluding the development manifest. It saves
`selection.json` and a starter `source_review.csv` under `source_study/`. It uses no
finder predictions, offence filters, or tag-condition filters. `--sample-size`,
`--seed`, `--exclude-manifest`, and `--output-dir` are explicit overrides.

The saved study was drawn from 22,594 files after excluding the original 36 sources.
All 30 were kept, including one petikan. Source observations were saved before running
the unchanged finder. The [study report](outputs/02_reasoning_index/source_study/review.md)
connects those observations to code choices and records the current limitations.
The expanded CSV contains the source evidence and subsequent finder comparison.

Keep this selection fixed; the sampler refuses to replace an existing study. To rerun
the finder on those same sources, use its saved selection with the normal indexer:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/scripts/index_reasoning.py --source-dir "C:\path\to\XML-corpus" --manifest data/indo-law-cleaned/outputs/02_reasoning_index/source_study/selection.json --output-dir data/indo-law-cleaned/outputs/02_reasoning_index/source_study/finder
```

Source observations stay separate from replaceable generated finder files. The next
random sample would exclude all 79 inspected sources. Changing the sampling pool or
seed defines a new study, rather than silently changing the existing development set.

## What justifies continuing?

The source inspections show recurring, explicit article introductions and element
headings that general rules can recover across different document styles. This
supports developing a deterministic finder with visible review states. Known malformed
headings, unresolved article links, repeated material, and imperfect endings remain
documented in the [source findings](outputs/02_reasoning_index/source_review.md).

The [separate source-first review](outputs/02_reasoning_index/review/review.md) now
applies those criteria to seven additional files, with rules held fixed. It locates
six of ten reference analyses at least partly, misses four, and emits two extra
conclusion candidates. One whole source and two individual core analyses are usable
as-is under the stated criteria. This targeted diagnostic sample does not estimate
population accuracy; Codex-assisted judgments still need researcher confirmation.

The random 30-file study supports searching across sections: 12 sources have reasoning
outside the expected tag, three present tags include the disposition header, and 17
sources have inline/wrapped discussion starts. It also identifies contextual start/end,
heading attachment, and citation-grammar failures. Its [source-backed design table](outputs/02_reasoning_index/source_study/review.md)
explains why the current components exist, rather than treating code behavior as its
own justification. These are development findings, not held-out accuracy.

This approach uses fresh bounded workers for source selection and a
deterministic builder for candidate packets. The source findings inform the worker guide
and review criteria. The builder does not run a worker or judge completeness.
Complete manually reviewed passages can still support translation work. Finder rules
were unchanged during both reviews and this preparation. Final cohort selection,
near-duplicate/source identity review, judgment-level splits and automatic dataset
acceptance remain unimplemented.
The 15 manually prepared translation packets remain a separate development input;
their preparation did not change finder rules or rerun the saved finder studies.

## Codex Luna sectionizer

All experiment-specific work belongs under
[`codex-luna-sectionizer/`](codex-luna-sectionizer/README.md). A worker proposes exact
line/column boundaries for the whole block, article analyses and elements.
Its builder resolves those coordinates, separates reasoning passages from routine setup
context and emits an additional `analyses` index. It rejects invalid coordinates,
invalid nesting or order, overlapping targets, mismatched source fingerprints and
unsupported inline markup. Descriptive labels need not match verbatim. The current
translation code is unchanged and still projects only passage/context IDs and text.

[The batch helper](codex-luna-sectionizer/scripts/batch.py) initializes common inputs
and complete worker requests. The [progress controller](codex-luna-sectionizer/scripts/progress.py)
reuses one batch folder and maintains its live `cases.csv`, continuing only `not_run`
rows. Running and finished cases are not dispatched again; unstarted cases need no
placeholder report. Each attempted case retains its request, selection, report and valid
packet under `codex-luna-sectionizer/outputs/<CSV-name>/`, with existing single `run_001`
folders reused in place. Cases use the original
XML filename stem, and new byte-preserved snapshots keep their original XML names in
`source_snapshots/`; SHA remains metadata. The coordinator accepts several CSVs and
processes them sequentially. The collection planner supplies lists of at most 250.
The builder does not change the 15 manual
packets or their manifest, launch models, retry selections, allocate splits or accept a
research dataset. Existing batches keep their recorded layouts and outcomes. The latest
coordinate run has 99 candidates and one skip; all 3,501 saved slices matched the XML
in read-only inspection. The first theft collection batch stopped at 40 candidates,
one skip and 209 unstarted rows. Continuation preparation removed only the artificial
not_run reports, retaining finished cases and frozen code. No automated tests or new
model calls accompanied this progress update.
The next continuation reached 83 candidates, one skip, one failure and 165 unstarted
rows. A live translation refactor changed shared files and blocked the former whole-file
comparison. The [frozen runtime](codex-luna-sectionizer/scripts/frozen_runtime.py) now
authenticates and loads the saved code archive for packet builds and progress refresh.
This restored the current status table without changing user edits or case artifacts.

## Audit baseline and interpretation

The audit's `xml_quality.csv` has one row per source and `section_quality.csv` one row
per direct XML child section. `summary.json` aggregates observations; `run.json`
records settings and source/code fingerprints. Flags can overlap and are not rejection
rules. An absent tag does not establish absent reasoning, and supplied classification
is not independently verified.

The saved baseline parsed 22,630 files. Two contain no document text; 12,008 contain
an exact `_unk_` marker. `_unk_` is an unknown token introduced in the supplied corpus
normalisation; the marker does not reveal the missing word. Counts use whitespace
tokens, not model tokens. No automatic text correction is performed.

To audit a separately supplied corpus:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/scripts/audit_xml.py --source-dir "C:\path\to\XML-corpus"
```

The audit keeps source bytes unchanged. Eight readers are used by default, source
paths are ordered deterministically, and results go to a new audit directory.
`--workers`, `--config`, and `--output-dir` are explicit overrides. Existing audit
directories are refused. No audit rerun or automated tests were performed in this cleanup.

## Source documentation

Nuranti, E. Q., Yulianti, E., and Husin, H. S. (2022). *Predicting the Category and
the Length of Punishment in Indonesian Courts Based on Previous Court Decision
Documents*. Computers, 11(6), 88. [DOI](https://doi.org/10.3390/computers11060088).
Sections 4.2.2–4.2.3 discuss source normalisation and annotation. The authors'
[IndoLaw repository](https://github.com/ir-nlp-csui/indo-law) documents the XML format.
The particular audit measurements and finder rules are this project's design.
