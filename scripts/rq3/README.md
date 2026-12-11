# RQ3: fine-tuning Qwen3.5-9B on the teacher data

Four fine-tuned models, each trained once from the same base and the same 1,236
training pairs (160 validation pairs only monitor the loss):

| Config | Target the model learns | Translated with | Student prompt |
|---|---|---|---|
| `w1_zs` | labelled trees | a1 (`direct_compiled`) | zero-shot |
| `w1_fs` | labelled trees | a1 | few-shot (the base a1 prompt) |
| `w0_zs` | final SR | a0 (`direct`) | zero-shot |
| `w0_fs` | final SR | a0 | few-shot (the base a0 prompt) |

For each config: train 2 epochs -> merge the checkpoints at 0.5, 1, 1.5 and 2 epochs ->
translate `validation_100` with each -> choose one -> translate `test_100` once, with
that one only.

```text
python scripts/rq3/run_all.py
```

runs the six steps for the four configs and skips what is already done. Each step is
also its own script and takes config names (`python scripts/rq3/03_train.py w0_fs`).
It needs Linux and an NVIDIA GPU, the vLLM environment and Qwen3.5-9B weights from
`scripts/rq/` (steps 1-2), and the prepared pairs from `scripts/sft/`.

| Step | Script | Writes | Time per config on our machine |
|---|---|---|---|
| 1 install | `01_install.py` | `work/training/unsloth-environment/` | once, minutes |
| 2 profile | `02_profile.py` | `data/sft/theft/tokenized/qwen9b_final_<config>_v001/` | not timed (no GPU) |
| 3 train | `03_train.py` | `runs/training/qwen35_9b_final_<config>_v001/` | 13-27 hours |
| 4 export | `04_export.py` | `work/training/exports/qwen35_9b_final_<config>_<tag>_merged_v001/` (4 x about 18 GB), `work/rq3/serving/` | not timed |
| 5 validate and choose | `05_validate.py` | `runs/evaluation/rq3-final-<config>-val100-001_qwen35_9b_final_<config>_<tag>_01` (4 runs), `runs/training/.../checkpoint_choice.json` | 5-25 hours |
| 6 test | `06_test.py` | `runs/evaluation/rq3-final-<config>-<tag>-test100-001_qwen35_9b_final_<config>_<tag>_01` | 1.3-5.4 hours |

`<tag>` is `e05`, `e10`, `e15` or `e20` (0.5, 1, 1.5, 2 epochs). These names are the
ones our runs have, so a fresh run writes into the same places. If a step stops,
run the same command: training resumes from its last checkpoint (every 3 updates)
and translation from its last finished case.

## Settings

| File | Holds |
|---|---|
| `configs/rq3/training/<config>.json` | The recipe: base `Qwen/Qwen3.5-9B` at revision `c2022362`, LoRA r 16, alpha 32, dropout 0 on the language layers; AdamW, LR 1e-4, linear decay to 0 over both epochs, 5 % warm-up, weight decay 0.01, grad-norm 1.0; micro-batch 1 x 8 accumulation (310 updates); seed 42; BF16, SDPA attention, gradient checkpointing; length ceiling 65,536 tokens (w1) or 102,400 (w0; two W0 pairs exceed 81,920), nothing truncated; validation loss every 0.5 epoch |
| `configs/rq3/translate/<config>.json` | Translation of each checkpoint: workflow, prompt style, schema output, `observe` checks, Qwen sampling (temperature 0.7, `configs/generation/qwen35_non_thinking.json`), 8 cases at a time. The served name, case list and connection are filled in per checkpoint |
| `configs/serving/models/qwen35_9b.json` | The server settings; step 4 adds the export path and its manifest hash in `work/rq3/serving/` |
| `configs/environments/unsloth-constraints.txt`, `unsloth.txt` | The pins used to install the fine-tuning environment, and its full `pip freeze` |

Generated files go to `work/rq3/` (server profiles, experiment configs, plans, resume
configs) and are rewritten identically on every run; nothing in `configs/` is edited.

## The checkpoint choice

Fixed on 2 December, before any result: the checkpoint with the fewest broken SRs
(cases without a valid final SR) on `validation_100`; on a tie the earlier one. No
judge and no loss are used. `05_validate.py` writes the counts per checkpoint and the
outcome of every case to `checkpoint_choice.json`, and refuses to change the choice
once a test run of another checkpoint exists.

Our choices (SR / broken on the 100 validation decisions):

| Config | 0.5 epoch | 1 epoch | 1.5 epochs | 2 epochs | Chosen |
|---|---|---|---|---|---|
| w1_zs | 46 / 54 | 41 / 59 | 50 / 50 | 54 / 46 | 2 epochs (`e20`) |
| w1_fs | 48 / 52 | 49 / 51 | 56 / 44 | 50 / 50 | 1.5 epochs (`e15`) |
| w0_zs | 62 / 38 | 45 / 55 | 57 / 43 | 58 / 42 | 0.5 epoch (`e05`) |
| w0_fs | 55 / 45 | 49 / 51 | 67 / 33 | 56 / 44 | 1.5 epochs (`e15`) |

All four checkpoints come from one schedule, so only the last is fully decayed; the
0.5-epoch checkpoint is not the same as a separate 0.5-epoch run.

## Our runs

With our published data in place (`python scripts/fetch_data.py sft rq3 translation`),
`run_all.py` skips install, profiling, training and
export, recomputes the four choices from the validation runs (the same as above) and
reports the test runs done. Checked on 8 December:

- `configs/rq3/training/*.json` equal each training run's `resolved_config.json`.
- The generated server profiles and experiment configs equal the 16 profiles and 32
  experiments our runs used (kept in `configs/archive/serving/sft-final/` and
  `configs/archive/experiments/sft-final/`), apart from the experiment ID and the
  connection path, which the plan sets.

How our runs differ from what these scripts do, none of it touching the data, recipe
or decoding:

- They ran through `run_sft_final.sh` on the DGX (kept in `scripts/archive/rq3/`), which
  also waited for free memory, ran each heavy step in its own systemd scope, dropped
  cached files (`free_file_cache.py`) and pinned each export by editing
  `configs/serving/sft-final/*.json` with `sed`.
- On 3 December the w0_zs training process was killed by `systemd-oomd` at update 47 and
  resumed from checkpoint 45. From then on training ran with
  `UNSLOTH_DISABLE_PINNED_MEMORY=1` (unpinned host copies of the same bytes); w1_zs was
  trained before that, with the default. These scripts always set it.
- Fine-tuning and serving share one GPU and its memory: training starts only with the
  recipe's `min_available_gib_before_start` free (60 GiB for w1, 72 GiB for w0), a
  server with 48 GiB. Run one step at a time.

The fine-tuned weights cannot be expected to come out bit-identical on other hardware
or library builds, and translation samples at temperature 0.7, so a fresh run gives
close but not equal numbers.

## Translate again with our adapters

Training is the expensive part. To translate again without it, fetch the teacher data
and the training runs, but not our translation runs:

```text
python scripts/fetch_data.py sft rq3
python scripts/rq/01_install.py && python scripts/rq/02_download.py
python scripts/rq3/run_all.py
```

`fetch_data.py rq3` gives each training run's records and, for the checkpoints at 0.5,
1, 1.5 and 2 epochs, `checkpoints/checkpoint-<78|155|233|310>/` with the LoRA adapter
(`adapter_model.safetensors`, `adapter_config.json`, `trainer_state.json`); the
optimizer states are not published. The training records say `completed`, so step 3
skips. Step 4 merges each adapter onto Qwen3.5-9B at the pinned revision
(`training/export.py`, which first checks the token profiles and prepared pairs against
the hashes the training run recorded). Steps 5 and 6 then translate validation_100,
choose and translate test_100 as above.
