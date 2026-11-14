# Theft experiment: preparation record and next commands

This is the preparation record for the active theft candidate collection. Historical
batch evidence, actions executed in the 9 November session, and future commands are
labelled separately. Commands run from the project root and use ordinary Python;
RTK is an agent-side wrapper, not a project dependency.

## Current checkpoint

```text
Audit -> seeded batch lists -> Codex sectionization -> candidate export
                                                      completed: 2,208 cases
    -> actual translation-input screening              2,070 included / 138 excluded
    -> full train / validation / test split             1,656 / 207 / 207; seed 42
    -> active validation / test selection               100 each; 107 each retained
    -> comparative translation                         launcher prepared; not run
    -> silver selection / SFT preparation / training    future implementation
    -> reconstruction / judging / comparison           partly implemented, not run here
```

Exported packets are mechanically eligible candidates with pending content review.
The earlier unfiltered allocation is archived. The new allocation contains only
packets that passed source/basic/prepared-input checks. No approved silver collection,
SFT run or comparative result is claimed here. Saved translation runs remain historical
evidence; this preparation record does not replace their own run summaries.

## 10 November: input-validator screening and filtered allocation

The user approved replacing heuristic warning-based screening with the actual
translation-input validators, excluding failures and then allocating the remaining
packets. Screening v2 calls `check_packet`, `translator_input` and
`select_prepared_input` directly in strict mode. The last function is the same
prepared-input projection used by staged/direct_compiled. No new validator rules,
LLM checks, prompt compilation or text repairs were introduced.

The earlier pattern report and its implementation were first preserved in
`deprecated/data_preparation/theft_v1_pattern_screening_20261110.zip`. The earlier
unfiltered split/50-case lists remain in the separate allocation archive below.

Executed commands:

```powershell
python -B -X utf8 scripts/screen_nl_packets.py --pool-manifest data/nl_packets/theft/v1/manifest.json --replace
python -B -X utf8 -m data_preparation.splits --pool-manifest data/nl_packets/theft/v1/manifest.json --config configs/data_preparation/splits.json
python -B -X utf8 scripts/select_holdouts.py --config configs/data_preparation/theft_holdouts.json
```

| Result | Cases |
| --- | ---: |
| Exported candidates checked | 2,208 |
| Passed input validation | 2,070 |
| Excluded: prepared-input `expected_string` | 138 |
| Train | 1,656 |
| Validation, full role | 207 |
| Test, full role | 207 |
| Selected validation / test | 100 / 100 |
| Remaining validation / test, still held out | 107 / 107 |

All 138 excluded packets have null element headings; the original validator rejects
them. Element-free analyses and broad Ad/context wording patterns are not separately
excluded. The first failed validation layer is retained per packet; this is not an
exhaustive list of every possible issue inside a rejected packet.

`screening/packets.csv` and `summary.json` now record actual included/excluded decisions,
validator errors and implementation/input fingerprints. They are the pre-allocation
snapshot; current packet paths are in `index.csv`, the manifest and split CSVs.
The splitter authenticates the completed screening and assigns only passing cases.
Rejected files are retained in `packets/excluded/`, with unassigned membership and
reason `packet_screening_excluded`. They cannot enter selected holdouts.

```text
packets/
  train/                         1,656
  validation/selected/             100
  validation/remainder/            107
  test/selected/                   100
  test/remainder/                  107
  excluded/                       138
```

Use `splits/train.csv`, `validation_100.csv` and `test_100.csv` as experiment input
lists. Full `validation.csv`/`test.csv` still cover 207 cases each. The root pool
manifest/index retain all candidates for inventory, including excluded cases; they
are not the filtered experiment list. Seeds and 80/10/10 category stratification are
unchanged. No small training subsets or replacement 50-case lists were generated.
The comparison template's `test_100.csv` path exists again with the new membership.

Screening, splitting and holdout selection completed through the actual commands.
No model calls or separate automated tests were run. Passing establishes current
input compatibility only; it does not establish correct legal divisions, complete
reasoning or successful downstream model generation.

## Earlier 10 November step: return to export and exploratory screening (superseded)

The user requested undoing the previous allocation so questionable packets can be
listed and filtered before new roles are drawn. This preserves all 2,208 exported
packet contents and the completed sectionizer evidence. The exact earlier pool metadata
and all split/holdout/50-case lists are archived in
`deprecated/data_preparation/theft_v1_before_screening_20261110.zip`.
Historical split/holdout sections below describe the superseded allocation.

Commands for this change:

```powershell
python -B -X utf8 -m data_preparation.reset_splits --pool-manifest data/nl_packets/theft/v1/manifest.json --archive deprecated/data_preparation/theft_v1_before_screening_20261110.zip
python -B -X utf8 scripts/screen_nl_packets.py --pool-manifest data/nl_packets/theft/v1/manifest.json
```

The reset restores `packets/<XML-ID>.json`, clears allocation fields and removes the
active `splits/` directory after archiving its contents. Screening saves two files:
`screening/packets.csv` and `screening/summary.json`. Flags identify observable metadata
or text patterns; they do not establish semantic invalidity. Source text and `_unk_`
are preserved. No exclusion policy, replacement split or new holdout sample is applied
in this increment. The splitter refuses to proceed from a report-only screening result.

Future order: review flags -> apply agreed exclusions -> use the existing 80/10/10
splitter -> select 100 validation/test cases with the existing holdout recipe.
The old comparison recipes' split paths remain unavailable until that allocation exists.
The screening command was repeated with `--replace` after a final output-path guard
was added; this regenerated the same report-only findings with the final code fingerprint.
No model calls or separate automated tests accompany this preparation operation.

The report inspected all 2,208 candidates and flagged 429 distinct packets; 1,779
had none of these warnings. Counts below overlap (a packet can have several flags):

| Rule | Packets |
| --- | ---: |
| Missing/null/blank element heading | 138 |
| At least one article analysis without element blocks | 40 |
| Heading-only element block | 0 |
| Ad-number marker after a block's opening | 189 |
| Incomplete Ad marker at the end of an element | 14 |
| Definition/finding cue in internal context | 89 |

Forty packets have an element-free **analysis**, compared with 15 packets having no
element blocks anywhere. These are different counts, not conflicting inventories.
All seven previously discussed null-heading cases were flagged; `df9262bd...` also
has a trailing `a d` marker. No exclusion category has been applied.

Targeted source/packet inspection, not an independent accuracy estimate:

- `023e78f615876f92b58538b5be4dcc64`: context `c162`/`c165` contains actual element
  conclusions immediately before the next headings. This warning found substantive
  reasoning left outside the intended preceding element.
- `0442aed3b366507e864bae02dbe1b08c`: context `c159` merely announces that every element
  must be satisfied. The broad reasoning-cue rule matches, but does not prove a bad split.
- `0282a3e7368c3b878f2aaa9999da9024`: XML line 265 ends with `ad`; line 266 begins
  `2 unsur ...`. The next heading's prefix was attached to the preceding element.
- `0034080b5e150e1dcec9017c61038c7a`: an opening announcement precedes `ad 1` in the
  same block. The marker rule matches a normal introduction, not a swallowed later element.
- `0ecd8e96d7b0d84aea77a95ae9f6b5c4`: the subsidiary analysis explicitly adopts the
  primary findings. No new element blocks is legitimate here.
- `133fd790b48b3bbdcb5f8c370fc109c3`: an element-free analysis consists of the alternative
  charge introduction/choice. This is different from substantive element-by-element reasoning.

As illustrations only, excluding missing-heading packets would remove 138; combining
missing headings, element-free analyses and trailing markers would remove 190 unique
packets. Neither policy has been chosen or executed. Broad marker/context matches
must not be reported as confirmed sectionization errors. False negatives remain possible.

Future holdout selection now validates roles against allocated membership, permitting
screening-excluded packets to remain unassigned. This integration received source
inspection only; filtered splitting and holdout execution are deferred until a policy
is agreed. The authorized reset and report generation are the runtime evidence here.

## 1. Corpus batching: historical completed preparation

The authoritative batch plan is
`data_preparation/codex_luna_sectionizer/batches/corpus/manifest.json`.
It records generator version 1.1.0, seed `20261025`, maximum batch size 250 and the
audit fingerprint. Theft sources were selected by supplied category `pencurian`,
shuffled and divided into ten work-assignment CSVs. These batches were not dataset splits.

The theft stage contains 2,398 sources: nine batches of 250 and one of 148. Original
lists are in `batches/corpus/01_theft/` relative to the sectionizer workspace.

The following is the equivalent current CLI recipe, not a command rerun in this
session and not a claim to recover the original shell invocation:

```powershell
python -B -X utf8 -m data_preparation.collection --audit data_preparation/outputs/xml_audit/20261020-baseline-v1/xml_quality.csv --output-dir data_preparation/codex_luna_sectionizer/batches/corpus --seed 20261025 --batch-size 250
```

An existing plan cannot be overwritten. Reuse the frozen CSVs for this experiment;
choose a new output directory for a genuinely new plan. The planner also schedules
non-theft material, but that material is outside the active theft export.

## 2. Codex sectionization: historical completed execution

The Codex sectionizer was run on all ten theft batches. Each worker received a saved
request and selected source spans; the frozen Python builder constructed the packet
and mechanical report. Scope: full examined article/charge and element discussions,
including Ad 1, substantive inter-element reasoning, and separately marked setup
context. The final overall conclusion was excluded.

Per-case requests, selections, reports and packets remain under
`data_preparation/codex_luna_sectionizer/outputs/<batch>/`. `theft_001` has an extra
`run_001/` level. Batch metadata and CSVs record execution outcomes and provenance.

| Batch | Assigned | Succeeded | Failed | Skipped |
| --- | ---: | ---: | ---: | ---: |
| theft_001 | 250 | 246 | 1 | 3 |
| theft_002 | 250 | 248 | 2 | 0 |
| theft_003 | 250 | 245 | 2 | 3 |
| theft_004 | 250 | 244 | 5 | 1 |
| theft_005 | 250 | 236 | 8 | 6 |
| theft_006 | 250 | 240 | 9 | 1 |
| theft_007 | 250 | 243 | 3 | 4 |
| theft_008 | 250 | 237 | 10 | 3 |
| theft_009 | 250 | 247 | 3 | 0 |
| theft_010 | 148 | 144 | 2 | 2 |
| Total | 2,398 | 2,330 | 45 | 23 |

No batch has a `running` or `not_run` row. Some earlier worker records still lack
finish timestamps; batch completion is not a substitute for the export's worker check.

For future coordination, these are current command patterns, not new executions:

```powershell
python -B -X utf8 data_preparation/codex_luna_sectionizer/scripts/progress.py prepare --batch-csv batches/corpus/01_theft/theft_010.csv
python -B -X utf8 data_preparation/codex_luna_sectionizer/scripts/progress.py refresh --batch-dir data_preparation/codex_luna_sectionizer/outputs/theft_010
```

`prepare` initializes or reopens the batch; it does not launch all model workers.
Worker coordination follows the saved coordinator prompt and uses only `not_run`
assignments. The full sectionizer is not currently a single unattended shell script.
New batches can supply an explicit external XML directory through `--corpus-root`.

## 3. Candidate export: executed 9 November 2026

The actual underlying command was:

```powershell
python -B -X utf8 -m data_preparation.export --config configs/data_preparation/theft_export.json
```

The export recipe explicitly selects all ten theft batch directories, output
collection `theft`, dataset version `v1`, category `pencurian`, existing development
exclusions and review policy `allow_pending`. Packet bytes and sectionizer evidence
were preserved. The older mixed `preparation_check_20261028` collection was removed
after the new export completed.

| Decision | Cases |
| --- | ---: |
| Included | 2,208 |
| Development exclusion | 102 |
| Failed sectionization | 45 |
| Skipped sectionization | 23 |
| Missing worker finish timestamp | 20 |
| Total considered | 2,398 |

Included entries all have category `pencurian`, pending review, and distinct source
hashes. Missing completion metadata is an eligibility exclusion, not a finding that
the corresponding packet has bad legal content.

Read the output at `data/nl_packets/theft/v1/`:

- `manifest.json`: translation input references and preparation provenance.
- `packets/`: 2,208 unchanged packet copies.
- `index.csv`: case/category/review index.
- `selection.csv`: every inclusion or exclusion and its reason.
- `summary.json`: effective config, fingerprints, counts and completion status.

The exporter validates source copies and mechanical eligibility; it does not perform
content review. Rejected decisions remain excluded even with `allow_pending`.
Reproduction requires the same batch snapshots, audit, policies and exporter version.
Existing dataset versions cannot be overwritten; identical inputs reproduce packet
membership/bytes, while execution timestamps differ.

## 4. Splitting: executed 9 November, archived 10 November 2026

The user selected 80/10/10. The executed configuration
`configs/data_preparation/splits.json` specifies seed 42 and `train_subset_sizes: []`.

The actual underlying command was:

```powershell
python -B -X utf8 -m data_preparation.splits --pool-manifest data/nl_packets/theft/v1/manifest.json --split-id main --config configs/data_preparation/splits.json
```

The split completed with all 2,208 cases: 1,766 train / 221 validation / 221 test.
Lists are now saved in `data/nl_packets/theft/v1/splits/` as `train.csv`,
`validation.csv` and `test.csv`, plus `membership.csv` and `summary.json`. No small
subset files were created. The summary pins the input/configuration/code fingerprints,
seed, role counts and list hashes. Packet content review remains pending. No model calls
or separate automated tests were run.

The initial command above used the former `--split-id main` interface. The later
layout change removed that layer and moved the existing packet files into
`packets/train/`, `packets/validation/` and `packets/test/`. It used the saved assignment
lists, not another random split. No packet copies were created. The root manifest,
index, split lists and summary references were updated, retaining original allocation
provenance and packet hashes. The script now performs this layout on first allocation:

```powershell
python -B -X utf8 -m data_preparation.splits --pool-manifest data/nl_packets/theft/v1/manifest.json --config configs/data_preparation/splits.json
```

The command refuses an existing allocation; it is the reproduction command after
exporting a fresh dataset version, not an instruction to reshuffle the current one.

The earlier alternative of 2,008 / 100 / 100 was a review/API-budget proposal,
not the selected allocation or an established statistical requirement. Exact-count
allocation is not currently a splitter option; its configuration accepts ratios.

The ratio balances training volume, validation workload and the precision/coverage
of held-out comparisons. A smaller holdout costs less but yields less stable estimates
and fewer examples of uncommon constructions. No power analysis established that
100 cases suffice to detect the improvements of interest. The selected 80/10/10
retains larger holdouts than that earlier budget-oriented proposal.

The current splitter randomly assigns whole judgments within supplied offence
categories using deterministic seeded streams. All cases here are theft, so category
stratification effectively reduces to a seeded random whole-judgment split.
It rejects repeated judgment identities and identical source bytes. It does not
detect every near-duplicate or linked proceeding.

Length stratification is a possible refinement, not current behavior. For this
translation task, four bands based on the total length of target `passages[].text`
could balance short and long reasoning across roles. Character counts are reproducible
across model tokenizers, but are only a proxy for difficulty and cost. Define bands
before allocation; do not select a seed based on model performance. No length-balanced
split has been implemented or executed in this session.

A read-only profile of all 2,208 exported packets used `sum(len(p["text"]) for p in
packet["passages"])`, excluding context. Target lengths range from 229 to 53,610
characters; the 25th percentile is 5,935, median 8,273.5 and 75th percentile 11,838.25
(inclusive quartiles). This describes input variation, not model difficulty or measured
token usage, and supplies a concrete reason to consider coarse length bands.

Save only full membership, train, validation and test lists here. Keep early subset
generation disabled. Future experiment-time selection will take counts/percentages
and incremental remainders from the same frozen roles; that interface remains pending.

Background: [scikit-learn's cross-validation guide](https://scikit-learn.org/stable/modules/cross_validation.html)
explains separate validation/test roles, grouped observations and the purpose/limits
of stratification. It does not establish a uniquely correct ratio for this research.

## 4a. Earlier holdouts: selected and subsequently archived 10 November 2026

The user chose to retain all original held-out cases and select 100 active validation
and 100 active test cases. The other 121 in each role remain held out; no cases move
to training. Training membership and its 1,766 cases are unchanged.

The command is:

```powershell
python -B -X utf8 scripts/select_holdouts.py --config configs/data_preparation/theft_holdouts.json
```

The recipe uses seed 42 and shuffles each frozen held-out role independently. The
script preserves full validation/test CSVs, adds the active and remainder CSVs, and
moves files into the following folders without copying or changing packet bytes:

```text
packets/
  train/                    1,766
  validation/
    selected/                 100
    remainder/                121
  test/
    selected/                 100
    remainder/                121
splits/
  train.csv
  validation.csv            full 221-case role
  test.csv                  full 221-case role
  validation_100.csv        active validation selection
  test_100.csv              active test selection
  validation_remainder.csv
  test_remainder.csv
  membership.csv
  summary.json              allocation plus holdout-selection provenance
```

The comparison template now selects `splits/test_100.csv`. Original split-role
membership is preserved. No model calls, training, reconstruction, judging or separate
automated tests accompany this preparation operation.

## 5. Comparative translation: prepared, not executed

The entry point is `scripts/run_comparison.py`. Its config,
`configs/comparisons/theft_translation.json`, selects a shared experiment template
and the allowed `direct`/`staged` systems. The template is
`configs/experiments/theft_translation.template.json`.

Edit the template to select the input list, provider/connection, generation profile,
temperature, output allowance, concurrency and correction/reconstruction policy.
The launcher changes only system, condition ID and output root. Each generated
condition is passed to the existing `execute_experiment()` runner; it does not start
vLLM or implement another translation procedure.

These commands will make model calls when executed; none were run in this session:

```powershell
python scripts/run_comparison.py --config configs/comparisons/theft_translation.json --run-id q4b_001 --system direct
python scripts/run_comparison.py --config configs/comparisons/theft_translation.json --run-id q4b_002 --system staged
python scripts/run_comparison.py --config configs/comparisons/theft_translation.json --run-id q4b_003 --system both
```

Supply `--env-file .env.local` when required by the selected provider. Omit `--system`
to use the config's ordered systems. Every invocation needs a fresh `--run-id`.

The starter template points to the saved `splits/test_100.csv` and an example Qwen
connection; replace the connection with the independently started server's exported
profile. The earlier lists were archived during the reset; the current filtered
`test_100.csv` now exists at that same configured path with new membership. Earlier
saved model runs retain their own original inputs and selection records.
For development, point a copied template at train/development inputs; do not tune the
method on the final test set. Numerical settings are editable starting values.

Selected conditions execute sequentially, with normal configured case concurrency
inside each condition. All selected configs are resolved before the first model call.
A failed/interrupted condition stops the comparison, retaining remaining conditions
as not run. There is no automatic comparison resume, result reuse or extra retry.
Both systems share inputs and call settings, but their different call counts mean
this is not an equal-total-token-budget comparison.

```text
runs/comparisons/<run_id>/
  comparison.json                selected comparison configuration
  template.json                  saved shared experiment template
  configs/direct.json            concrete condition config, when selected
  configs/staged.json
  summary.json                   condition status and output pointers
  evaluation/direct/             ordinary translation experiment artifacts
  evaluation/staged/             ordinary translation experiment artifacts
```

The `evaluation/` level comes from the template's experiment purpose; translation-only
execution does not imply a judge was run. Case artifacts retain the existing numbered
layout. The parent summary organizes execution, not semantic-quality comparison.
The launcher received source inspection only: no tests, compilation, fixtures or calls.

## 6. Remaining end-to-end handoffs

1. Case-level 80/10/10 allocation is complete at `splits/`; reuse these memberships.
2. Finish staged and align direct; add configured experiment subsets and compatible-result continuation.
3. Generate candidates from train/validation, review/select targets and format SFT pairs.
4. Implement training configs/scripts separately, then serve selected checkpoints.
5. Use shared test inputs for frozen model/pipeline conditions, reconstruct if selected,
   run the judge, and aggregate compatible evaluation results.

The comparison launcher supplies direct/staged condition selection. It does not yet
implement silver acceptance, training, arbitrary model grids, experiment-time sampling,
reconstruction of selected saved runs or cross-condition semantic aggregation.
