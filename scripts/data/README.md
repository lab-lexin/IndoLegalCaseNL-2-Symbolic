# Data preparation: from the indo-law corpus to the splits

Each step is one script. The scripts take no arguments: their settings are in
`configs/data/`, starting from `configs/data/pipeline.json`. They work from any
folder, in a Linux shell or Windows Terminal, with Python 3.10 or newer and no
extra packages.

```text
python scripts/data/run_all.py
```

`run_all.py` runs the steps in order and skips the ones already done, so running it
again continues where it stopped. Each step can also be run alone, for example
`python scripts/data/05_screen.py`. On Linux, `python3` may be the command name.

## Before you start

1. **Corpus.** Clone the indo-law repository at the commit in
   `configs/data/corpus.json`, so that its `dataset/` folder is at the path given
   there (`../../indo-law/dataset`, relative to the project root):

   ```text
   git clone https://github.com/nano141004/indo-law ../../indo-law
   git -C ../../indo-law checkout 67340338adbc63021630947d905627eef0d7e43f
   ```

   Run these from the project root, or change `root` in `corpus.json`.
2. **Luna outputs.** `python scripts/fetch_data.py data` puts the published Luna
   outputs in place (and our audit, packets and splits, which the steps then find
   done); see [03_sectionize.md](03_sectionize.md). Without them the run stops at step 3.

## The steps

| Script | Does | Reads | Writes |
|---|---|---|---|
| `01_audit.py` | Checks every XML file: parsing, section tags, metadata, damage markers, duplicates | the corpus; `configs/data/audit.json` | `data_preparation/outputs/xml_audit/20261020-baseline-v1/` |
| `02_plan_batches.py` | Splits the decisions by offence label into batch lists of at most 250 (seed 20261025) | the audit | `data_preparation/codex_luna_sectionizer/batches/corpus/` |
| `03_sectionize.py` | Checks that the ten theft batches from Luna are present and finished ([how Luna runs](03_sectionize.md)) | `data_preparation/codex_luna_sectionizer/outputs/theft_*` | nothing |
| `04_export.py` | Collects the valid packets into one pool, leaving out the development decisions | the batches; the audit; `configs/data/theft_export.json`, `export.json`, `development_sources.csv` | `data/nl_packets/theft/v1/` |
| `05_screen.py` | Runs the translation input checks on every packet | the pool | `data/nl_packets/theft/v1/screening/` |
| `06_split.py` | Splits the screened packets 80/10/10 (seed 42), per whole decision | the pool and its screening; `configs/data/splits.json` | `data/nl_packets/theft/v1/splits/`; moves packet files into `packets/<role>/` |
| `07_holdouts.py` | Picks 100 validation and 100 test decisions (seed 42) | the split lists; `configs/data/theft_holdouts.json` | `splits/validation_100.csv`, `test_100.csv`, two `_remainder.csv` lists |

## Counts in our data

| After | Decisions |
|---|---|
| Corpus | 22,630 |
| Theft label (step 2) | 2,398, in 10 batches |
| Export (step 4) | 2,208. Left out: 102 development decisions, 45 failed, 23 skipped by Luna, 20 with no recorded worker finish time |
| Screening (step 5) | 2,070. Left out: 138 with an element heading that has no value |
| Split (step 6) | 1,656 train, 207 validation, 207 test |
| Held out (step 7) | 100 validation and 100 test; 107 of each kept aside |

The experiments use `data/nl_packets/theft/v1/splits/test_100.csv` and
`validation_100.csv`; the training data comes from `train.csv`.

## What a rerun gives

From the same corpus commit and the published Luna outputs, a rerun writes the same
batch lists, packets and split lists, and the same counts. The summary files differ
only in what describes the run itself: the time it ran, the Python version and the
hashes of the code and configs used.

Each step refuses to overwrite its own output. To redo a step, move its output folder
away first. Step 6 moves packet files inside the pool, so redoing steps 5 or 6 means
starting again from step 4.
