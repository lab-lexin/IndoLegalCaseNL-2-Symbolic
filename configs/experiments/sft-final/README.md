# Final SFT on the complete theft dataset (W1 and W0)

Prepared 2 December. The earlier runs are in [sft-clean](../sft-clean/README.md). They were
compared on test100, so they are development results. Here the checkpoint is chosen on
validation, and test100 is run once, last.

## Data

All 1,656 train and 207 validation cases were attempted (v026 train_001-005, v027
train_005_rest-train_018 and validation_all). Clean targets only (`clean_only`): nothing
repaired, nothing flagged. Saved records: 1,236 train and 160 validation. Validation
targets are unreviewed silver (`validation_review_policy: allow_unreviewed`) and serve
only to monitor the loss. No packet, case or source is in two splits.

## Configs

Four configs. W1 targets labelled trees and runs a1 (`direct_compiled`); W0 targets the
final SR and runs a0 (`direct`). zs is zero-shot in training and inference, fs few-shot.

| Config | Workflow | Prompt | Training config |
| --- | --- | --- | --- |
| w1_zs | a1 | zero-shot | `configs/training/qwen35_9b_final_w1_zs.json` |
| w1_fs | a1 | few-shot (the base a1 prompt) | `configs/training/qwen35_9b_final_w1_fs.json` |
| w0_zs | a0 | zero-shot | `configs/training/qwen35_9b_final_w0_zs.json` |
| w0_fs | a0 | few-shot (the base a0 prompt) | `configs/training/qwen35_9b_final_w0_fs.json` |

W0 was added on 3 December, while w1_zs validation inference was running. The W0 configs
equal the W1 ones except data, output, length ceiling (102,400 tokens, because two cases exceed 81,920; nothing is truncated) and the start reserve (72 GiB).

All four have the same cases, recipe and seed. zs and fs have the same targets. One fresh 2-epoch run
(user decision, 2 December; first planned as 1 epoch) from the pinned base: 310 updates,
LoRA r16/alpha 32 (language layers), LR 1e-4 with linear decay to 0 over both epochs,
warm-up 5% (16 updates), microbatch 1 x 8, seed 42, 65,536-token ceiling, BF16. Decoding is that of the other
experiments (a1 direct_compiled, temperature 0.7, `configs/generation/qwen35_non_thinking.json`).

## What is saved while training (`runs/training/qwen35_9b_final_w1_<config>_v001`)

- `metrics.jsonl`: every update: loss, grad norm, learning rate, epoch, time, and the
  validation metrics.
- `eval_summary.jsonl`: validation loss before training and at 0.5, 1, 1.5 and 2 epochs
  (updates 78, 155, 233, 310).
  `case_loss` is the mean over cases. `token_loss` weights by answer tokens, as the
  training loss does, so compare that one with the training loss.
- `eval_cases.jsonl`: the loss and answer tokens of every validation case at each check.
- `milestones.json`: which update is 0.5, 1, 1.5 and 2 epochs.
- `checkpoints/`: every 3 updates and the four milestones, all kept (about 0.54 GB each, with
  optimizer state).
- Also the resolved config, dataset manifest, environment and code hashes, status, and
  `work/training/logs_sft_final/` (console, chain, inference logs, selection records).

After a resume, an update or a check can appear twice in these files. Use the last
record of each step.

## Choosing the checkpoint

The four checkpoints run the a1 workflow on the 100 validation inputs
(`splits/validation_100.csv`, drawn with the splits on 10 November, like test_100). No
judge is used. Rule, fixed before any result: fewest broken SRs (no valid final SR); on a
tie, the earlier checkpoint (`work/training/pick_checkpoint.py`). The other 107 inputs
(`validation_remainder.csv`) can be added with `valrest`. Choose between zs and fs on the
same validation inputs, before test.

All four come from one schedule, so only the last one is fully decayed (LR 5.3e-5 at 1
epoch). The 1-epoch checkpoint is not the same as a separate 1-epoch run.

## Commands (DGX project root)

```bash
tmux new -s sft-final-all 'bash work/training/run_sft_final.sh all'             # the four configs, each: train, export x4, val100 x4, choose, test100
tmux new -s sft-final-w1fs 'bash work/training/run_sft_final.sh w1_fs full'     # one config, all of it
tmux new -s sft-final-w1fs 'bash work/training/run_sft_final.sh w1_fs'          # one config up to the choice (stage run)
tmux new -s sft-final-w1zs 'bash work/training/run_sft_final.sh w1_zs valrest'  # the other 107 inputs; refused once test100 has started
tmux new -s sft-final-w1zs 'bash work/training/run_sft_final.sh w1_zs test'     # test100 of the chosen checkpoint
```

Chains queue on one lock. Repeating a command continues it and skips finished steps. With
several configs, one that fails is reported and the next starts. Each config runs test100
once, with the checkpoint validation chose. Naming one config as the final model is a
choice to make on validation as well. `free_file_cache.py` runs with every chain.

## Interruptions

3 December, 22:42: `systemd-oomd` killed the w0_zs tmux pane at update 47 (last checkpoint
45), with the chain in it. Available memory had gone from 40 to 18.5 GiB in 45 seconds
during one micro-batch. Since then training, exports and inference run in their own systemd
scope, so such a kill ends only that step: training resumes from the last checkpoint and a
plan is retried. `free_file_cache.py` now also covers saved checkpoints. No recipe, data or
decoding setting changed. 
The cause: micro-batch 5 of update 48 is an 80,340-token case, the first one over 65,536
tokens (4 such cases in W0, none in W1). Unsloth's pinned host copies then move to 1 GiB
blocks (32 layers, +32 GiB), on top of the smaller blocks it keeps. From the next launch
`run_sft_final.sh` sets `UNSLOTH_DISABLE_PINNED_MEMORY=1` (exact-size, freed copies, same
bytes). Checked: Unsloth source, live memory map, shell syntax and scope exit codes on the
DGX. Not run: a real kill and resume, or training with the unpinned setting.
