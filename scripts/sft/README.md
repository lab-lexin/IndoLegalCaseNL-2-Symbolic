# SFT teacher data: from the splits to training pairs

The teacher (a3 staged pipeline, DeepSeek v4.1 Flash) translates every train and
validation decision. The clean results become the fine-tuning pairs.

```text
python scripts/sft/run_all.py
```

runs the three steps in order and skips what is already done. Each step is also its
own script. Python 3.10+, from any folder, on Linux or Windows. The scripts restart
themselves in UTF-8 mode, so `-X utf8` is not needed.

Before this, the data part must be done (`scripts/data/`), because the batches are
cut from `data/nl_packets/theft/v1/splits/train.csv` and `validation.csv`.

| Step | Script | Reads | Writes | Model calls |
|---|---|---|---|---|
| 1 plan | `01_plan_batches.py` | `configs/sft/plan.json`, the split lists | `configs/sft/batches/*.json`, `data/sft/theft/manifests/*.csv`, `data/sft/theft/batches.csv` | no |
| 2 generate | `02_generate.py` | the batch configs, `.env.local` | `data/sft/theft/silver_generation/<batch>/` | **yes, paid** |
| 3 prepare | `03_prepare.py` | `configs/sft/prepare_{zs,fs}.json`, every batch | `data/sft/theft/prepared/final_{w0,w1}_{zs,fs}_v001/` | no |

## Two ways to run it

**With our teacher outputs.** `python scripts/fetch_data.py sft` downloads
`data/sft/theft/` into place, so that `data/sft/theft/silver_generation/train_001/summary.json` exists. Then
`run_all.py` checks the plan against the manifests, finds every batch done (no
calls) and finds the prepared folders done. Those are the exact folders our training
used (1,236 train and 160 validation pairs each), kept so that the training records
still match them by hash. To check them, prepare again into new folders: copy
`configs/sft/prepare_zs.json`, change `output` and `compiled_output`, and run
`python -m training prepare --config <copy>`. `train.jsonl` and `validation.jsonl`
come out byte-identical (see `data/sft/theft/ASSEMBLY.md`).

**A fresh teacher run.** Copy `.env.example` to `.env.local` and set
`OPENROUTER_API_KEY`. Then `run_all.py` plans the batches, generates them one after
another and prepares the pairs. The folders have the same layout as ours. The
teacher samples at temperature 1.0, so its outputs, and therefore which cases are
clean, will differ from ours; the counts will be close but not equal.

A single batch: `python scripts/sft/02_generate.py train_007`. If a batch stops
(network, credit, a killed process), the same command resumes it from the last
finished call. Resuming needs the same code: do not change `spo_legal/` or
`scripts/` while a batch is unfinished, or the runner refuses
(`resume_setup_changed_use_new_experiment_id`).

Watch a running batch from a second terminal:

```text
python scripts/run_experiment.py --watch data/sft/theft/silver_generation/train_007 --progress plain
```

## Settings

All in `configs/sft/`:

| File | Holds |
|---|---|
| `plan.json` | Split lists and their hashes; batch sizes (first 50, then 100, validation all); the teacher: a3 `staged`, few-shot, schema output, `observe` checks, no correction; OpenRouter `deepseek/deepseek-v4.1-flash-1017`, temperature 1.0, 4 cases at a time |
| `model/connection.json` | OpenRouter route: DeepInfra, fp8, no fallbacks |
| `model/none.json` | Reasoning off for every call |
| `model/unpacking_low.json` | Reasoning `low` for the Unpack call only |
| `batches/<batch>.json` | One experiment per batch, written by step 1 |
| `prepare_zs.json`, `prepare_fs.json` | Which batches to read, the student prompt style (zero-shot, few-shot), `clean_only` targets, unreviewed (silver) targets allowed |

## Outputs

```text
data/sft/theft/
  batches.csv                 one row per batch: split rows, config, manifest, output folder
  manifests/<batch>.csv       the batch's decisions in order, with their case number cNNNN
  silver_generation/<batch>/  the teacher run: cases/cNNNN/<attempt>/ (01_inputs,
                              02_translation, 05_final, run.json), summary.json, ...
  prepared/
    final_w0_zs_v001/         SR targets, zero-shot student prompt
    final_w0_fs_v001/         SR targets, few-shot student prompt
    final_w1_zs_v001/         property-tree targets, zero-shot
    final_w1_fs_v001/         property-tree targets, few-shot
  tokenized/qwen9b_final_*/   token counts per pair (written by scripts/rq3/02_profile.py,
                              part of fine-tuning)
  cases.csv                   (our data only) every case: batch, outcome, became a pair or not
  ASSEMBLY.md, assembly/      (our data only) how our runs were put into this layout
```

Each prepared folder has `train.jsonl` and `validation.jsonl` (one chat-format pair
per line), `provenance.jsonl` (where each pair came from, with hashes),
`exclusions.jsonl` (every case left out and why), `manifest.json` and `config.json`.

The validation pairs only monitor the training loss. The checkpoint is chosen on
`validation_100.csv`, which uses the packets alone.

## A pair is made only from a clean case

`target_policy: clean_only` keeps a case when its run completed, the final SR is
valid, the saved validation passed, no call needed a repair or left a diagnostic,
and the Labels handoff has no missing, unused or redeclared label. In our data,
train_001–004 and 60 cases of train_005 ran with the older checks (prompts 0.26), so
for them clean means
`first_pass_valid` with every call `passed_structure`. Failed cases stay in `silver_generation/` as they are; step 3 lists them
in `exclusions.jsonl`. The student prompt is rebuilt from the packet by the current
code, so step 3 runs on any machine without a GPU.
