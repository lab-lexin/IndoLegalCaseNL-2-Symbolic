# Data preparation: from XML to NL packets and splits

The output is the packet collection `data/nl_packets/theft/v1/` and its split lists.
Translation and fine-tuning read only these lists and packets.

**To run it, see [scripts/data/README.md](../scripts/data/README.md).** One command,
`python scripts/data/run_all.py`, runs every step; each step is also its own script.
This page explains what each step decides and where its code lives.

```text
indo-law XML -> 1 audit -> 2 batch plan -> 3 Luna sectionizing -> 4 export
             -> 5 screening -> 6 80/10/10 split -> 7 held-out 100 + 100
```

## Settings

All settings are in `configs/data/`:

| File | Holds |
|---|---|
| `pipeline.json` | Which settings file each step uses, the audit and batch-plan settings, and the fixed output folders |
| `corpus.json` | Where the corpus is (`../../indo-law/dataset`, relative to the project root), its repository and commit |
| `audit.json` | Expected XML tags, metadata fields and placeholder values for the audit |
| `theft_export.json` | The ten Luna batches, the category `pencurian` and the dataset name `v1` |
| `export.json` | Export policy: review requirement and the development exclusion list |
| `development_sources.csv` | The 163 decisions used during development; never exported |
| `splits.json` | Split mode `theft_only`, seed 42, ratios 80/10/10 |
| `theft_holdouts.json` | 100 validation and 100 test decisions, seed 42 |

## Code

| Step | Script | Module |
|---|---|---|
| 1 audit | `scripts/data/01_audit.py` | `data_preparation/audit.py` |
| 2 batch plan | `scripts/data/02_plan_batches.py` | `data_preparation/collection.py` |
| 3 Luna | `scripts/data/03_sectionize.py` (status), [03_sectionize.md](../scripts/data/03_sectionize.md) | `data_preparation/codex_luna_sectionizer/` |
| 4 export | `scripts/data/04_export.py` | `data_preparation/export.py`, `catalog.py` |
| 5 screening | `scripts/data/05_screen.py` | `data_preparation/screening.py` |
| 6 split | `scripts/data/06_split.py` | `data_preparation/splits.py`, `sampling.py` |
| 7 held-out | `scripts/data/07_holdouts.py` | `data_preparation/holdouts.py` |

Shared helpers: `xml_source.py` reads XML with original offsets, `paths.py` maps
older recorded paths to their current folders, `corpus.py` reads `corpus.json`.
`reset_splits.py` undoes a split; it was used once (10 November, see below) and is
not part of a normal run.

## 1. Audit

Reads every `.xml` file under the corpus folder and records, per file, whether it
parses, its metadata (`klasifikasi`, `sub_klasifikasi`, court, province, verdict,
status, URL), its section tags, damage markers and duplicates. It repairs nothing
and grades no legal content. The run record stores a hash of the whole corpus, so a
different corpus copy is visible.

Our audit: 22,630 files, run on 20 October with Python 3.11.9.

## 2. Batch plan

Groups the parsed decisions by the supplied `sub_klasifikasi` label: all theft
(`pencurian`) decisions first, then other known labels in proportion, then
decisions with no usable label. Each group is shuffled with seed 20261025 and cut
into lists of at most 250. These are work lists for Luna, not experiment splits.

Our plan: 2,398 theft decisions in 10 lists, 18,165 other known in 73 lists and
2,067 unlabelled in 9 lists. Only the 10 theft lists were sectionized.

## 3. Luna sectionizing

A Codex session gives each decision to a fresh `gpt-6-luna` worker. The worker
proposes line and column positions for the reasoning block, each examined charge or
article and each element discussion, including Ad 1; the final overall conclusion is
left out. Python copies the exact text and checks the structure; the model never
writes packet text. See the [Luna folder README](../data_preparation/codex_luna_sectionizer/README.md)
and [03_sectionize.md](../scripts/data/03_sectionize.md).

Each batch stores the exact builder code it ran (`01_inputs/code.zip`), and later
builds of that batch use that archive. New batches archive builder 0.9.4; our
batches ran 0.9.x builders recorded in their own `batch.json`.

## 4. Export

Reads the ten finished batches and keeps a decision only when Luna succeeded, the
packet passes the mechanical checks, the worker's finish time was recorded, the
copied text still matches its source XML, and the decision is not a development
decision. Packets are copied byte for byte. Review status stays `pending`: the
export does not claim a human checked the boundaries.

Our export: 2,398 considered, 2,208 included. Left out: 102 development decisions,
45 failed, 23 skipped by Luna and 20 `worker_not_finished`. The last 20 have valid
packets, but the coordinator never recorded their workers' finish times, so the rule
leaves them out. We keep that rule, so a rerun gives the same 2,208.

## 5. Screening

Runs the same input checks that translation runs before any model call: the source
check, the translator input and the prepared element structure, in strict mode.
A packet that fails is excluded; nothing is repaired. The summary records hashes of
the check code, and the split refuses a screening made with different check code.

Our screening: 2,070 included. All 138 excluded packets have an element heading
with no value (`null`).

## 6. Split

Takes all screened theft decisions and splits whole decisions 80/10/10 with seed 42,
stratified by category (in this theft-only set, a seeded split). Packet files move
into `packets/train/`, `validation/`, `test/`; excluded ones into `packets/excluded/`.
No packet's content changes.

Our split: 1,656 train, 207 validation, 207 test. This is the second split of this
pool: on 10 November the first one, made before screening existed, was undone with
`reset_splits.py` and archived in
`deprecated/data_preparation/theft_v1_before_screening_20261110.zip`.

## 7. Held-out lists

Shuffles each held-out role with seed 42 and takes the first 100 as the experiment
set: `splits/test_100.csv` and `splits/validation_100.csv`. The other 107 of each
are in the `_remainder.csv` lists and stay held out. Packet files move into
`selected/` and `remainder/` folders under their role. Running it again with the
same config only checks the saved lists.

## Output layout

```text
data/nl_packets/theft/v1/
  manifest.json, index.csv   one entry per packet, with its current path
  selection.csv              the export decision for every considered decision
  summary.json               export settings, input hashes and counts
  screening/                 packets.csv (decision and errors per packet), summary.json
  splits/                    membership.csv, train.csv, validation.csv, test.csv,
                             validation_100.csv, test_100.csv, *_remainder.csv, summary.json
  packets/<role>/[selected|remainder]/<packet_id>.json
```

The CSV lists use paths relative to the project root, so the same folder works on
every machine.
