# Reproduce the thesis

The work is a chain of steps. At every step you can **use our output** (download it)
or **run the step again** yourself. Every step after it then continues from whatever
is in place, ours or yours.

```text
XML corpus
  -> 1 data: audit, Luna sectionizer, packets, splits        scripts/data/
       -> 2 SFT teacher data (train, validation)            scripts/sft/
            -> 4 fine-tuning, RQ3                            scripts/rq3/
       -> 3 translation of test_100, RQ1 and RQ2             scripts/rq/
  3 and 4 -> 5 reconstruction, judge, scores                 scripts/eval/
```

Our outputs are on Hugging Face,
[nano1410/NL2SPO-indo-criminal-theft](https://huggingface.co/datasets/nano1410/NL2SPO-indo-criminal-theft),
in five groups. `python scripts/fetch_data.py <group>` downloads a group, checks every
file against `configs/publish/manifest.csv` and unpacks it at its own path.

## Setup

- Python 3.11 or newer, run from this folder. No package install is needed for the
  data, SFT and evaluation steps (matplotlib only for `analysis/ch4_figures.py`).
- While the dataset is private: set `HF_TOKEN` to a token that can read it.
- Model keys, only for the steps you run again: copy `.env.example` to `.env.local` and
  set `OPENROUTER_API_KEY` (teacher, reconstruction) and `SUBQ_API_KEY` (judge).
- GPU steps (3, 4): Linux with an NVIDIA GPU. Ours was one DGX Spark (GB10).

## Each step: use ours or run it again

| Step | Use ours | Run it again needs | Our time / size |
|---|---|---|---|
| 1 data | `fetch_data.py data` | the corpus; Luna in a Codex session for a new sectionization | minutes; Luna days |
| 2 SFT teacher data | `fetch_data.py sft` | step 1's splits; `OPENROUTER_API_KEY` (paid) | 19 batches |
| 3 translation, RQ1 and RQ2 | `fetch_data.py translation` | step 1's packets; GPU | about 1 + 57 + 18 hours |
| 4 fine-tuning, RQ3 | `fetch_data.py rq3 translation` | step 2's pairs; GPU | per config 13-27 h training, 5-25 h validation, 1-5 h test |
| 5 evaluation | `fetch_data.py eval` | translation runs; `OPENROUTER_API_KEY` and `SUBQ_API_KEY` (paid) | 943 reconstructions, 4,464 judge requests |

Each folder's own README has the details: [data](scripts/data/README.md),
[SFT](scripts/sft/README.md), [RQ1/RQ2](scripts/rq/README.md), [RQ3](scripts/rq3/README.md),
[evaluation](scripts/eval/README.md).

### 1 Data

Steps 1-7 turn the XML corpus into packets and split lists.

- **Use ours:** `python scripts/fetch_data.py data`. This gives the audit, Luna's batches and
  outputs, the XML snapshots they point to, the 2,208 packets, the screening and the splits.
  Later steps read `data/nl_packets/theft/v1/` only.
- **Run again from our Luna outputs:** clone the corpus at the pinned commit
  (`configs/data/corpus.json`), then fetch `data` but move `data/nl_packets/theft/v1/` and
  `data_preparation/outputs/xml_audit/` away. Then run `python scripts/data/run_all.py`. It
  writes the same batch lists, packets and split lists as ours.
- **Run Luna again:** see [03_sectionize.md](scripts/data/03_sectionize.md). An agent does
  not repeat itself, so this gives a different dataset and a different test_100.

Each data step refuses to overwrite its own output: move the folder away to redo it.

### 2 SFT teacher data

The teacher (a3 staged workflow, DeepSeek v4.1 Flash) translates every train and
validation decision. The clean results become the fine-tuning pairs.

- **Use ours:** `python scripts/fetch_data.py sft`, then `python scripts/sft/run_all.py`
  finds every batch done and makes no call. These are the exact pairs our training used.
- **Run again:** needs `data` (the split lists) and `OPENROUTER_API_KEY`. The teacher samples
  at temperature 1.0, so the pairs will differ from ours.

### 3 Translation of test_100, RQ1 and RQ2

Six workflows on Qwen3.5-9B (RQ2) and the staged workflow on three smaller models (RQ1),
served locally with vLLM.

- **Use ours:** `python scripts/fetch_data.py translation`. `scripts/rq/03_run_rq2.py` and
  `04_run_rq1.py` then report every run done; `configs/rq{1,2}/runs.json` names our folders.
- **Run again:** needs `data`. `python scripts/rq/run_all.py` installs vLLM, downloads the
  four models and translates. Fresh runs go to new folders (`rq2-test100-001_*`,
  `rq1-test100-001_*`), and later steps use them when ours are absent.

### 4 Fine-tuning, RQ3

Four fine-tuned models: labelled trees or final SR, zero- or few-shot prompt. Each is
trained 2 epochs; the checkpoints at 0.5, 1, 1.5 and 2 epochs are translated on
validation_100; one is chosen; test_100 is translated once with it.

- **Use ours:** `python scripts/fetch_data.py sft rq3 translation`, then
  `python scripts/rq3/run_all.py` skips everything and recomputes the four checkpoint
  choices from the validation runs.
- **Translate again with our adapters (no training):** `fetch_data.py sft rq3` without
  `translation`. Step 4 merges our LoRA adapters onto Qwen3.5-9B; steps 5 and 6 translate.
  See [Translate again with our adapters](scripts/rq3/README.md#translate-again-with-our-adapters).
- **Train again:** `fetch_data.py sft` (or your own step 2), then `scripts/rq3/run_all.py`.
  The weights will not be bit-identical, so the choice and scores can differ.

### 5 Reconstruction, judge and scores

Every final SR of the 13 conditions is written back to text by DeepSeek v4.1 Flash
without the source, then judged against the source by SubQ Snap 1.3 (prompt v14.3).

- **Use ours:** `python scripts/fetch_data.py translation eval`, then
  `python scripts/eval/run_all.py`. It makes no call: it checks that the saved configs,
  judge inputs and labels follow from the runs, and writes the Chapter 4 report to
  `runs/report/subq/`. Its four data files are identical to the thesis copies.
  `analysis/` then gives the remaining thesis numbers and figures ([analysis/README.md](analysis/README.md)).
- **Judge again, our reconstructions:** fetch both, move the `*-test100-subq-snap13`
  folders away, set `SUBQ_API_KEY`, run `scripts/eval/run_all.py`.
- **Reconstruct and judge again:** fetch `translation` only (or use your step 3 and 4
  runs) and run `scripts/eval/run_all.py` with both keys.

## Mixing ours and yours

- A step counts as done when its own record says so (a run's `summary.json`, a training
  run's `status.json`), not because a folder exists.
- To redo a step while ours is in place, move its output folder away, **and every
  output after it**. Later steps check what they read: the evaluation step stops when a
  reconstruction config or judge input no longer matches its run.
- Every script continues where it stopped when run again with the same command.

## What does not come out exactly the same

Hosted models (teacher, reconstruction, judge) and Luna do not answer the same way
twice. The local models translate at temperature 0.7 with several cases at once.
Fine-tuned weights depend on hardware and library builds. Steps that only compute
(data export, splits, prepared pairs, checkpoint choices, scores) give the same data
from the same inputs; only their run records (time, Python version, code hashes) differ.

## Not in the dataset

- The XML corpus: <https://github.com/nano141004/indo-law> at the commit in
  `configs/data/corpus.json`.
- Base model weights: Hugging Face, at the revisions in `configs/serving/models/`
  (`scripts/rq/02_download.py`).
- Merged fine-tuned models and full training checkpoints: made from the adapters.
- The second judge (Perplexity Decider), development runs, superseded judges and the
  manual judge review.
