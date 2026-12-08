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

### 30 November: zs now uses all batches through train_010

W1 ep2 has finished (`rq3-q9b-clean-w1-ep2-test100-001`). It produced 47 SRs (41 with
findings, 6 clean), against 40 after one epoch. It still has 53 cases without an SR, 48
of them from a repeated object key, the same as after one epoch. The improvement comes
from fewer loops.

Zero-shot never ran on the 528 cases. Its prepare config now adds the finished v027
batches `train_008_rest`, `train_009` and `train_010`: the same DeepSeek teacher and a3
prompt 0.27, about 180 more clean candidates. They were generated locally and synced to
the DGX on 30 November. The data goes to `data/sft/theft/prepared/clean_t010_{w0,w1}_zs_v001`
and the W1 run to `runs/training/qwen35_9b_clean_w1_zs_t010_v001` (1 epoch). The chain
checks that every first-run case is still there with the same target, and that every case
has the trained system prompt and no demonstrations. The earlier W1/W0 models cannot be
continued on this data, because a different dataset is a different run. So zs is a fresh
LoRA on the larger set. The inference configs, serving profile and plan names stay
`w1_zs`.

```bash
tmux new -s sft-zs 'bash work/training/run_sft_zs_ep2.sh zs'   # W1 only (default)
```

### 1 December: zs + half an epoch, and few-shot on the same 710 cases (W1 only)

W1 zs results: 37 SRs (4 clean). Its training loss ended about where W1 epoch 1 did
(0.125 against 0.130 over the last 10 updates). Both are standard follow-ups:

| Version | What it is | Training config | Starts from |
| --- | --- | --- | --- |
| zs_ep15 | zs + 45 updates (about half an epoch, 360 of the 710 cases), zero-shot. Learning rate 3.5e-05 with linear decay, about where a single 1.5-epoch run would be at update 89. Seed 43. | `qwen35_9b_clean_w1_zs_ep15.json` | zs checkpoint-89 |
| fs | Few-shot, the same 710 cases, 1 epoch, fresh LoRA. It differs from zs only in the prompt. | `qwen35_9b_clean_w1_fs.json` (data: `prepare_theft_clean_paired_t010.json`) | Base Qwen3.5-9B |

The fs data step checks two things. Its cases, order, targets and system prompt equal
zs, with only the example block added. And the first run's 528 cases are byte-identical
in both prompt and target. Inference uses `w1_{zs_ep15,fs}_a1_compiled_direct_test100.json`
(zero-shot and few-shot respectively). Plans `rq3-q9b-clean-w1-{zs-ep15,fs}-test100-001`.

```bash
tmux new -s sft-zs-ep15 'bash work/training/run_sft_zs_ep2.sh zs_ep15'
tmux new -s sft-fs      'bash work/training/run_sft_zs_ep2.sh fs'
```

### 1 December: zs 2 epochs (W1 only)

`zs_ep2` trains one more full epoch from zs checkpoint-89, the same recipe as few-shot
ep2: 89 updates, learning rate 5e-05 with linear decay, seed 43. Every case is seen
exactly twice. Continuing from zs_ep15 for another half epoch was not used: it would
draw a second random half, so some cases would be trained twice and about a quarter
not at all. Config `qwen35_9b_clean_w1_zs_ep2.json`, inference
`w1_zs_ep2_a1_compiled_direct_test100.json` (zero-shot), plan
`rq3-q9b-clean-w1-zs-ep2-test100-001`.

```bash
tmux new -s sft-zs-ep2 'bash work/training/run_sft_zs_ep2.sh zs_ep2'
```

### 2 December: all W1 results so far (test100, a1 workflow, temperature 0.7)

| Run | Cases | Prompt | Training | Loss, last 10 updates | SR (clean) | Repeated key | Objects, median |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Base a1 | – | few-shot | – | – | 97 (7) | 2 | 37 |
| W1 v002 | 528 | few-shot | 1 epoch, 66 updates, LR 1e-4 | 0.130 | 40 (5) | 47 | 74 |
| ep2 | 528 | few-shot | v002 + 66 updates, LR 5e-5 | 0.115 | 47 (6) | 48 | 81.5 |
| zs | 710 | zero-shot | 1 epoch, 89 updates, LR 1e-4 | 0.125 | 37 (4) | 56 | 77 |
| zs_ep15 | 710 | zero-shot | zs + 45 updates, LR 3.5e-5 | 0.121 | 49 (6) | 45 | 73 |
| zs_ep2 | 710 | zero-shot | zs + 89 updates, LR 5e-5 | 0.103 | 40 (9) | 57 | 70 |
| fs | 710 | few-shot | 1 epoch, 89 updates, LR 1e-4 | 0.123 | 41 (5) | 52 | 70.5 |

W0 v001 (528, few-shot a0, 1 epoch): 38 SRs plus 5 invalid, against 79 for base a0.
All W1 versions fall within 37–49. Exact McNemar tests on the same 100 cases find no
pair of versions different at 0.05 (15 pairs, uncorrected; the closest is zs against
zs_ep15, 37 and 49, p = 0.065). This does not show that they are equal: no version was
run twice, so run-to-run noise at temperature 0.7 is not measured, and 100 cases can
miss a real difference of about 10 SRs. 528 -> 710 cases gave 40 -> 41 with the same
recipe. Training loss does not order the versions by SR count. Median minutes per
update: zs 3.3, zs_ep15 2.1, zs_ep2 2.0, fs 6.1 (few-shot has 1.47 times the tokens;
the rest depends on other load on the DGX, so it is not a cost of the prompt alone).
These test100 runs were used to choose between versions, so they are development
results.
