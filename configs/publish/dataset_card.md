---
license: agpl-3.0
language:
- id
pretty_name: NL2SPO Indonesian criminal theft case decisions
tags:
- legal
- indonesian
- symbolic-representation
- court-decisions
---

# NL2SPO: Indonesian theft case decisions to a symbolic representation

The data and run outputs of an undergraduate thesis that translates the explicit
reasoning of Indonesian theft case decisions into an SPO-based symbolic representation (SR).
A separate model writes each SR back to text, and a judge compares that text with the
source.

Code, settings and the step-by-step guides are in the code repository:
<https://github.com/lab-lexin/IndoLegalCaseNL-2-Symbolic>. Its `REPRODUCE.md` says, step
by step, how to use these outputs or run each step again. This dataset only holds the
files the code reads and writes.

## Get it

From the root of the code repository:

```text
python scripts/fetch_data.py                 # everything
python scripts/fetch_data.py eval            # one group
```

It downloads the files listed in `configs/publish/manifest.csv`, checks each sha256 and
unpacks every archive in place. Each `.tar.gz` here holds exactly one folder of the
project, at the same path (for example `runs/evaluation/rq2-q9b-a0-test100-subq-snap13.tar.gz`
holds `runs/evaluation/rq2-q9b-a0-test100-subq-snap13/`). `MANIFEST.csv` lists every
file with its group, file count, size and sha256.

## Groups

| Group | Contents | Used by |
|---|---|---|
| `data` | XML audit, Luna sectionizer batches and outputs (theft_001-010) with the XML snapshots they point to, the 2,208 packets with screening and train/validation/test splits | `scripts/data/` |
| `sft` | The teacher runs (19 batches: train and validation), the prepared fine-tuning pairs of the four configs, their token profiles | `scripts/sft/`, `scripts/rq3/` |
| `rq3` | The four training runs' records and the LoRA adapters of their 16 exported checkpoints | `scripts/rq3/` |
| `translation` | The translation runs: RQ2 (six workflows, Qwen3.5-9B), RQ1 (four smaller models), RQ3 (16 validation_100 runs and the four chosen test_100 runs) | `scripts/eval/`; replay of `scripts/rq/`, `scripts/rq3/` |
| `eval` | For the 14 conditions: the reconstruction runs (DeepSeek v4.1 Flash) and the judge runs (SubQ Snap 1.3, prompt v14.3) | `scripts/eval/` |

With all groups in place, each step script finds its work done and makes no model call;
the evaluation step recomputes the thesis scores from these files.

## Not included

- The XML corpus: <https://github.com/nano141004/indo-law> at commit
  `67340338adbc63021630947d905627eef0d7e43f` (AGPL-3.0).
- Base model weights (Qwen3.5-9B, Qwen3.5-4B, Gemma 4 E4B, Gemma 4 E2B, SEA-LION v4.5 E2B): from
  Hugging Face, at the revisions pinned in `configs/serving/models/`.
- Merged fine-tuned models (about 18 GB each) and full training checkpoints: the code
  merges an adapter onto the base model (`scripts/rq3/04_export.py`).
- Development runs, superseded judges and the manual judge review.

## License and content

The packets and runs contain text of Indonesian court decisions taken from the corpus
above, which is licensed AGPL-3.0; this dataset is released under the same license.
The decisions are public documents as published by the courts.
