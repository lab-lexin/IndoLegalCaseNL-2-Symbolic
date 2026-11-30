# RQ3 clean SFT: W1 and W0 on test100

Two Qwen 9B models fine-tuned on the 528 clean paired cases (v026 train_001-005 plus
v027 train_005_rest/006_r2/007/008, no OpenDesign; see docs/SFT_IMPLEMENTATION.md).
Each one is evaluated with the workflow whose output it was trained on:

| Model | Training run (checkpoint-66, last; no validation) | Workflow config |
| --- | --- | --- |
| W1 (trees) | runs/training/qwen35_9b_clean_w1_v002 | w1_a1_compiled_direct_test100.json (a1, direct_compiled) |
| W0 (final SR) | runs/training/qwen35_9b_clean_w0_v001 | w0_a0_direct_spo_test100.json (a0, direct) |

The workflow configs copy configs/experiments/rq2-realigned/a1_compiled_direct.json and
a0_direct_spo.json and change only the experiment ID and model name. That means few-shot,
schema output, observe, no correction, temperature 0.7, thinking off, concurrency 8 and
remaining-context output, the same as the realigned base runs. The serving profiles in
configs/serving/sft-clean copy configs/serving/rq2/qwen35_9b_kv24_shared.json (24 GiB KV,
eight sequences, 262144 context, port 8010) and pin the merged exports
work/training/exports/qwen35_9b_clean_{w1,w0}_merged_v001 by export-manifest SHA256.
The prompts are the ones the training data was built with; do not change the a0/a1
prompt files while comparing.

Plan (W1 first, then W0, one model served at a time), from the DGX project root:

```bash
./work/serving/environments/vllm032/bin/python scripts/run_experiment_plan.py \
  --config configs/experiment_plans/sft-clean/qwen35_9b_clean_w1_w0_test100.json \
  --run-id rq3-q9b-clean-w1w0-test100-001
```

Outputs: runs/evaluation/rq3-q9b-clean-w1w0-test100-001_<model-id>_01; plan records in
work/experiment_plans/rq3-q9b-clean-w1w0-test100-001/. Repeat the same command and run ID to
resume.

## Follow-up, 29 November: zero-shot (1 epoch) and few-shot 2 epochs

Two new versions of each model. Everything else stays as above: the same 528 cases and
targets, the same LoRA, data length, guard values and decoding.

| Version | What changes | Training config | Starts from |
| --- | --- | --- | --- |
| zs | Prompt has no demonstrations (`prompt_style: zero-shot`) in training and inference. The system prompt and case input are unchanged. 1 epoch, fresh LoRA. | `configs/training/qwen35_9b_clean_{w1,w0}_zs.json` (data: `prepare_theft_clean_paired_zeroshot.json`) | Base Qwen3.5-9B |
| ep2 | One more epoch on the same few-shot data, which gives 2 epochs in total. | `configs/training/qwen35_9b_clean_{w1,w0}_ep2.json` | checkpoint-66 of `qwen35_9b_clean_w1_v002` / `qwen35_9b_clean_w0_v001` |

The ep2 version is a new training stage (`run.initialize_adapter`), not an exact resume.
An exact resume refuses any change to the epoch count, because the epoch count is part
of the resume contract. So the optimizer restarts. To approximate the second epoch of a
single 2-epoch run, the stage's learning rate is 5e-05 with linear decay, which is about
where a 132-update schedule would be at update 66 (0.53e-4). The seed is 43 instead of
42, so the cases come in a different order from epoch 1.

Inference configs: `{w1_zs,w1_ep2}_a1_compiled_direct_test100.json` and
`{w0_zs,w0_ep2}_a0_direct_spo_test100.json`. Serving profiles:
`configs/serving/sft-clean/qwen35_9b_clean_{w1,w0}_{zs,ep2}.json`. Their
`manifest_sha256` stays `FILL_AFTER_EXPORT` until the export exists; the chain script
fills it in. There is one plan per model and version:
`configs/experiment_plans/sft-clean/qwen35_9b_clean_{w1,w0}_{zs,ep2}_test100.json`, with run IDs
`rq3-q9b-clean-{w1,w0}-{zs,ep2}-test100-001`.

One command per version, from the DGX project root. By default it runs W1 only (user
decision, 30 November). Add `w0` or `both` to include W0:

```bash
tmux new -s sft-ep2 'bash work/training/run_sft_zs_ep2.sh ep2'        # W1, 2 epochs, few-shot
tmux new -s sft-zs  'bash work/training/run_sft_zs_ep2.sh zs'         # W1, zero-shot, 1 epoch
tmux new -s sft-ep2-w0 'bash work/training/run_sft_zs_ep2.sh ep2 w0'  # W0 only when asked
```

For each model, the chain trains, exports, writes the export hash into the serving
profile, and runs that model's plan. With `both`, W1 results come before W0 trains.
Memory-stopped attempts give up only when 3 resumes in a row reach no further update
(`progress.json`). W1 ep2 keeps checkpoints every 3 updates, since its resume contract is
fixed. The runs not yet started (W0 ep2, both zs) save after every update (515 MB each),
so a stop loses at most one update. `zs`
first builds, checks and profiles the zero-shot data. Before each GPU step the chain
waits until no other serving, training or plan of this account is running and enough
RAM is free. After a memory stop it resumes from the latest checkpoint. If both commands
are started, the second waits on `work/training/logs_zs_ep2/queue.lock` until the first
has finished. Logs are in `work/training/logs_zs_ep2/`: `chain_ep2.log` and
`chain_zs.log` give a step-by-step overview. Running a command again continues from
where it stopped.
