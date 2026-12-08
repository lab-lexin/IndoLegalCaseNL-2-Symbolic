# Direct Qwen3.5-9B SFT

## Steps and configs, 8 December

The final four runs (w1_zs, w1_fs, w0_zs, w0_fs) are now run by `scripts/rq3/`
(train, export, validation_100, checkpoint choice, test_100) with the recipes in
`configs/rq3/`; see [scripts/rq3/README.md](../scripts/rq3/README.md). The configs named
below (`configs/training/`, `configs/experiments/sft-*`, `configs/serving/sft-*`) are in
`configs/archive/`, and the DGX chain in `scripts/archive/rq3/`.

## Teacher data in one folder, 8 December

The teacher runs now sit in one layout, `data/sft/theft/silver_generation/<batch>/`,
one folder per planned batch (`data/sft/theft/ASSEMBLY.md` says which earlier run
each case came from). `configs/sft/prepare_zs.json` and `prepare_fs.json` replace
`configs/training/prepare_theft_final_*`; run into new folders, they give the same
`train.jsonl` and `validation.jsonl`. `data/sft/theft/prepared/` and `tokenized/` stay
the folders the training used, since the run and export records pin their manifests.
In a new prepare, `teacher_cohort` is `theft` for every pair; the 0.26/0.27 prompt
difference stays in `teacher_prompts` and `teacher_identity_sha256`. The sections below are a log and name the earlier folders
(`theft_v026`, `theft_v027`). Steps: [scripts/sft/README.md](../scripts/sft/README.md).

## Final W1 runs on the complete dataset, 2 December

1,236 train and 160 unreviewed validation targets; zs and fs, 2 epochs (310 updates),
checks and kept checkpoints at updates 78, 155, 233 and 310. Validation loss only monitors;
generation on the validation inputs chooses the checkpoint. Details, saved files and
commands: `configs/experiments/sft-final/README.md`.

## Clean follow-up: zero-shot and 2 epochs, 29 November

First results (test100) compared with the matched base runs:

| Model | Base workflow | Failed (no SR / invalid SR) | Base failed |
| --- | --- | --- | --- |
| W1 | a1 | 60 / 0 | 3 / 0 |
| W0 | a0 | 57 / 5 | 15 / 6 |

Most failures are a key repeated inside the up-front `objects` list (47 for W1, mostly
the same for W0). W0 also has `value_…_NNNN` counting runs that no stream check catches;
these reach the 24-hour timeout. The JSON is never malformed. The setup was checked:
identical prompt bytes, non-thinking template, supervised end token, no truncation, and
a merged export that differs only in LoRA-trained weights. Literature on SFT for long
structured outputs reports the same rise in repetition after SFT (ReaderLM-v2,
DharmaOCR).

Two separate follow-ups. Data, targets, LoRA and decoding are unchanged:
- **zs:** zero-shot prompts, 1 epoch. Configs: `prepare_theft_clean_paired_zeroshot.json`
  and `qwen35_9b_clean_{w1,w0}_zs.json`. The a1/a0 few-shot demonstrations show small
  object lists that contradict the a3-style targets, and the SFT targets already
  demonstrate the format. The chain checks that the zero-shot data has the same cases,
  order, targets and system prompt, and that only the demonstration block is gone.
- **ep2:** one more few-shot epoch from each first run's checkpoint-66. Config:
  `qwen35_9b_clean_{w1,w0}_ep2.json`, a new stage via `run.initialize_adapter`. Exact
  resume cannot change `num_train_epochs`. The learning rate of 5e-05 with linear decay
  approximates epoch 2 of a single 132-update run; the optimizer state restarts. Seed 43
  gives a new case order. Training loss was still falling at update 66 (0.24 → 0.13).

`training/formatting.py` now allows a new stage to resume its own checkpoint.
`training/train.py` builds a new stage's LoRA with the same Unsloth call as stage 1,
then copies the saved adapter in with strict key checks.

Run one version with `tmux new -s sft-ep2 'bash work/training/run_sft_zs_ep2.sh ep2'` (or `zs`)
(details in `configs/experiments/sft-clean/README.md`).

## Clean merged W0 and W1, 25 November

One paired dataset from the two OpenRouter cohorts (v026 and v027), clean targets
only. The OpenDesign cohort is deliberately excluded. Configs:
`configs/training/prepare_theft_clean_paired.json`, then
`qwen35_9b_clean_w0.json` (a0, final SR) and `qwen35_9b_clean_w1.json` (a1,
labelled trees). Outputs go to `data/sft/theft/` with no cohort in the name.

- **Batches:** theft_v026 train_001–005, theft_v027 train_005_rest, train_006_r2,
  train_007, train_008. Never list v027 `train_006`: it is the abandoned first
  attempt of train_006_r2. Do not list theft_v027_opendesign (user decision,
  25 November): it is a different gateway, and 55 of 100 train_009 cases needed
  `invalid_readable_id` repairs (phrase edge targets).
- **Clean (`target_policy: clean_only`):** with `translation_report` (runs since
  the 22 November check redesign), only `succeeded`, meaning no repair and no
  diagnostic. Older v026 runs stopped on any finding, so `first_pass_valid`, every
  stage `passed_structure`, and no correction. Both also need the Labels handoff to
  be exact (no missing, unused or redeclared label) and no final-SR repair. Then the
  usual checks run with the current code: SR schema 0.2 graph check, fixed sections,
  and for W1 the strict compile with an exact round trip to the teacher SR.
- **Why v026 counts as clean:** the replay of v026 train_001 through the current
  code (`work/refactor/snapshots/chk3/development/a3_observe_train001`) gives
  `succeeded` with zero findings and a byte-identical final SR for all 40 cases
  that v026 had completed. All 303 v026 targets also pass the Labels recheck.
- **Same representation:** every target in all three cohorts is SR 0.2. Root
  `{objects, sections}`, sections `{id, heading, statements, groups}`, statements
  `{id, spo}`, groups `{id, operator, members}`, AND/OR only.
- **Merged cohorts:** the teacher prompts were a3 0.26 (v026) and 0.27 (v027).
  Both used the same model, `deepseek/deepseek-v4.1-flash-1017`, through
  OpenRouter. Each target records `teacher_cohort` and
  `teacher_identity_sha256` (model plus translation prompt versions) in
  `provenance.jsonl`, and the manifest counts targets per `teacher_protocols`.
  The student prompts are compiled now from the current a0 (0.15) and a1 (0.6)
  templates. Do not change those templates between preparation and evaluation.
- **Retries:** a packet may appear in several batches (the v026 HTTP 403 cases are
  in v027 train_005_rest). At most one attempt may be usable, otherwise prepare
  stops. The others are listed under `other_attempts`. Examples follow the train
  split order.
- **Expected size**, from the saved records (before the current-code checks):
  528 = 303 v026 + 225 v027 (v027: 35 train_005_rest, 79 train_006_r2,
  63 train_007, 48 train_008). Excluded: cases that did not complete (including
  train_008's 40 HTTP 402 failures) and v027 `succeeded_with_findings`.
- **Training:** the same recipe as the paired v001 setup (BF16 language-only LoRA
  r16/α32, 1 epoch, microbatch 1 × accumulation 8, LR 1e-4 linear, 65,536-token
  ceiling, overflow blocks training, no validation), except warm-up 5% (about
  3 of 66 updates) and the memory reserves below. W0 and W1 differ only in paths.
- **Not beside a vLLM server:** `training train` takes every serving
  `port-*.lock` without waiting, so it refuses to start while an owned server runs.
- **Measured memory (completed5, 303 pairs, Unsloth):** PyTorch peak was
  29.1 GiB allocated / 32.7 GiB reserved. Host `MemAvailable` went from 115 to
  about 54 GiB in steady state, so training needs about 61 GiB of the GB10's shared
  memory. The first session sat at about 34 GiB free while other users' jobs also
  ran, and was stopped at 20.7 GiB by the old 24 GiB running reserve. Loading
  drops free memory by about 61–65 GiB (110 → 45 and 115 → 63 in the two
  sessions). The clean configs are sized for the shared DGX of 25 November
  without our own vLLM: about 77 GiB free (35 free plus the 41 GiB the b1/c1
  server held, with other users' jobs still running). They use start 70, running
  reserve 8, critical 4 and 5 low samples (10 s) before a stop. Expect about
  12–16 GiB free while training. A requested stop saves at the next update (with
  checkpoints every 5 updates) and the run can resume. The critical kill does not
  save.
- **26 November update:** W1 v001 started with 81 GiB free and used about
  54 GiB. It was stopped after 6 of 66 updates (about 10.5 min each) when free
  memory fell from 27 to 4.5–8 GiB, probably because of another user's job.
  Because an update takes 10 minutes, the 30 s stop grace cannot save, so a stop
  loses everything since the last checkpoint. Run v001 keeps checkpoint-5. Both
  configs now use running reserve 4, critical 2 and 15 low samples (30 s), with
  checkpoints every 3 updates. Start reserves are W1 60 and W0 72. W1 restarted
  fresh as `runs/training/qwen35_9b_clean_w1_v002`, because these values are
  part of the resume contract. W0 profile overflowed one case at 73,976 tokens
  (packet `fc590a0e…`, 57,726 response tokens), so W0 `max_length` is now 81920.
  All 528 cases fit, and the cases still match W1, whose longest case is 37,290
  tokens. The overflowing tokenization was moved to
  `work/backups/pre-guard-20261126/`. The chain
  `work/training/run_clean_w1_w0.sh` runs in tmux `sft-clean` (W1, then W0) and
  logs to `work/training/qwen35_9b_clean_w{1_v002,0_v001}.log`.

On the DGX, from the project root (synced 25 November; prepare needs no GPU):

```bash
P=work/training/unsloth-environment/bin/python
$P -B -m training prepare --config configs/training/prepare_theft_clean_paired.json
$P -B -m training profile --config configs/training/qwen35_9b_clean_w0.json
$P -B -m training profile --config configs/training/qwen35_9b_clean_w1.json
$P -B -m training preflight --config configs/training/qwen35_9b_clean_w0.json   # needs >= 70 GiB free
$P -B -u -m training train --config configs/training/qwen35_9b_clean_w0.json 2>&1 | tee work/training/qwen35_9b_clean_w0_v001.log
$P -B -u -m training train --config configs/training/qwen35_9b_clean_w1.json 2>&1 | tee work/training/qwen35_9b_clean_w1_v001.log
```

If either profile overflows, resolve the ceiling for both so that the cases stay matched.

## Matched W0 and W1 training

Run `python -B -X utf8 -m training prepare --config configs/training/prepare_theft_v026_paired.json`
to build a new paired dataset version from the five saved teacher batches. Choose
fresh output directories when rebuilding. W0 targets the final SR with the current
direct prompt. W1 targets labeled trees with the current compiled-direct prompt.
Both use the same packet order. W1 reads the staged encoding handoff and object labels,
requires strict W1 compilation and exact equality with the saved teacher SR, and
records the artifact hashes. A conversion failure excludes that packet from both
datasets. This checks preservation of the teacher target. Semantic review remains
separate.

The first paired version accepts 303 train cases and excludes 147 noncompleted
cases. There are no reviewed validation targets in either set. Both profiles were
built on DGX with matching order and zero overflows at 65,536 tokens. W0 has
7,465,405 total tokens and a median target length of 13,670. W1 has 4,502,760
total tokens and a median target length of 6,572.

Use `configs/training/qwen35_9b_paired_w0.json` and
`configs/training/qwen35_9b_paired_w1.json` with the DGX Unsloth Python. Profile each
config before training a new dataset version. Both train from the pinned base with separate output
directories, BF16 LoRA, one epoch, microbatch one and accumulation eight. Overflow
blocks training. If either profile exceeds the ceiling, resolve the length limit
for both together so case membership stays matched. For inference, route each
adapter through its own workflow and compare the final SR on the same validation
packets.

## Completed run and config-based inference, 17 November

The resumed run completed epoch 1 at update 38 on 17 November at 17:25 WIB.
Checkpoint-38 contains the adapter and full training state. Its selection rule is
last_checkpoint_no_validation. The resume summary's train_loss is not a whole-run
average; use per-update metrics (final update loss 0.08098), not the 0.00605 summary
as an estimate of full-epoch loss. No translation quality has been established.

Two exports are on DGX under work/training/exports/: qwen35_9b_completed5_adapter_v001
and qwen35_9b_completed5_merged_v001. The latter merges checkpoint-38 into the pinned
BF16 base, retaining tokenizer/prompt/training provenance and streaming-verified file
hashes for serving. All original checkpoints and the raw adapter remain available.

Choose configs/serving/sft/qwen35_9b_sft303.json, or the existing plan runner with
configs/experiment_plans/sft/qwen35_9b_sft303_validation5.json. The paired alternative
base_vs_sft303_validation5.json controls selection, prompts, sampling, context and
concurrency across original and tuned weights. No inference has been launched.
See [the serving guide](../spo_legal/serving/README.md#select-the-fine-tuned-qwen35-9b)
for commands, identity/hash verification and matched settings. Earlier limitations
below describe the implementation at their original checkpoint dates.

## 303-pair fine-tuning run, 16 November

The user authorized real fine-tuning on all currently eligible pairs. The completed5
config uses purpose=training, 303 pairs, a 65,536-token ceiling, one epoch (38 optimizer
updates), microbatch 1 and accumulation 8. No padding/truncation to the ceiling is
introduced. LR is 1e-4 with linear decay and zero warm-up, the same BF16 language-only
LoRA recipe and a fresh pinned base (no pilot adapter initialization). Save every
five updates and at the end, retain three checkpoints. Validation is absent, so the
selection rule is last_checkpoint_no_validation, not validation-best. The experiment
purpose still requires validation; training is a separate explicit purpose.

The full 64k tokenizer profile is ready: 303 pairs, zero overflows, 7,598,725 tokens,
longest sequence 58,897 tokens. GPU peak capacity for the longest example has not
been independently measured; the run retains the existing allocator and host guards.
Current source/config hashes and dataset bytes are checked on DGX before launch.
No separate tests, judge calls or model evaluation are included in this launch.

```bash
tmux attach -t qwen9b-sft-303
```

Run artifacts: runs/training/qwen35_9b_unsloth_completed5_v001. Console log:
work/training/qwen35_9b_unsloth_completed5_v001.log. Earlier pilot and checkpoint
artifacts are preserved; older recommendations below record planning history.

## Completed teacher cohort, 16 November evening

prepare_theft_v026_completed5.json freezes train_001 through train_005 into
prepared/direct_sr_v002: 303 structurally accepted unreviewed silver pairs from
450 attempted cases; 147 noncompleted cases excluded. No validation targets exist.
Canonical packets, final SR validity and section alignment were checked by prepare.

Full token profiling found 7,598,725 input-plus-target tokens, lengths 7,480–58,897,
median 23,038 and P95 45,032. At 32k, 57 pairs overflow; that blocked profile is
retained. The completed5 config instead proposes a 65,536-token ceiling, overflow
policy error and all 303 pairs, without truncation or forced padding to the ceiling.
Tokenizer fit does not establish GPU capacity: first verify a longest-example
training pass before launching this cohort. No new GPU training was launched.

Recommended development run: fresh base, Unsloth BF16 language-only LoRA, microbatch
1, accumulation 8, one epoch, max_steps=-1 (38 updates), LR 1e-4, no warmup for this
short run, save every 10 updates and at the end, retain 3 checkpoints. Pilot adapter
weights are not an initialization for this run. There are no reviewed validation
references yet, so this remains a development run with last-checkpoint selection,
not validation-selected evidence for the final experiment. Existing held-out splits
remain unchanged. Config: configs/training/qwen35_9b_unsloth_completed5.json.

## GB10 acceleration update, 16 November 2026

Observed execution: accelerated v004 completed two forward/backward accumulation
substeps by 14:05 WIB, about two minutes after entering training. No optimizer update
or checkpoint was confirmed at this handover. Initial compilation and differing
example lengths prevent extrapolating a speedup from those substeps alone. The log
still reports a causal-convolution fallback; not every operation is accelerated.

The native Transformers baseline reached update 1 in 42:52 (about 67 processed
tokens/second), then the user interrupted it. Its checkpoint-1 remains on DGX;
the stale `status:training` file is not evidence that a process is still alive.
Do not resume that checkpoint under a changed backend/software contract.

An accelerated candidate now uses `execution.backend:unsloth`, through the same
prepare/profile/supervise/train/export workflow. Absent that field, the native
Transformers path remains selected. Unsloth is imported before Transformers/TRL;
FastModel loads the pinned cached native multimodal checkpoint in BF16 without
quantization. Explicit language-linear target modules, rank/alpha, original
response-only labels, data membership and optimizer settings are preserved.
Unsloth supplies its optimized model paths and gradient checkpointing. A checkpoint
or export is not proof of equivalent predictions; backend equivalence remains to
be measured. New-stage adapter initialization under Unsloth is not yet verified.

The separate pilot config is `configs/training/qwen35_9b_unsloth_pilot.json`.
It retains the same 15 profiled pairs and accumulation of 8; warm-up is zero for
this ten-update diagnostic. Completed accumulation substeps now update progress.json
and print a line, so the first optimizer update no longer hides all intermediate
backward-pass progress. Checkpoint retention and resource guards remain active.

DGX environment: `work/training/unsloth-environment/bin/python`, a private package
overlay reusing the existing serving CUDA PyTorch without modifying it. Resolved
versions: Unsloth/unsloth_zoo 2026.11.4, torch 2.13.0+cu130, transformers 5.17.0,
TRL 1.15.0, PEFT 0.21.3. Installation constraints, resolver report, install/import logs
and environment freeze are under `work/training/`. Imports and pip check passed.
Source static checks passed; the accelerated pilot's execution evidence must be
checked separately before making a speedup or quality claim. Early loader failures
are retained under unsloth_pilot_v001/v002. The explicit cached snapshot excludes
non-runtime repository files from completeness checks. Attempt v003 exposed the
Unsloth scoped-list API difference; v004 uses an exact module-path regex to retain
the original target set. The active run is qwen35_9b_unsloth_pilot_v004.

The NVIDIA playbook recommends an isolated GPU-enabled container; Docker access
currently requires elevated privileges for this account. This private environment
is the non-container alternative, not a claim that all container instructions were
executed. No inference-only kernel is enabled as a substitute for training support.

To watch the accelerated pilot already launched on DGX:

```bash
tmux attach -t qwen9b-unsloth-pilot
```

For a fresh run only (existing output directories are refused):

```bash
work/training/unsloth-environment/bin/python -B -u -m training train --config configs/training/qwen35_9b_unsloth_pilot.json
```

References: [NVIDIA Spark/Unsloth playbook](https://build.nvidia.com/spark/unsloth/instructions)
and [Unsloth Qwen3.5 training guide](https://unsloth.ai/docs/models/qwen3.5/fine-tune).
The implementation notes below describe the native baseline unless stated otherwise.

This implements the initial fixed-recipe experiment: train a direct translator on
teacher-generated silver pairs, then compare it with the untuned checkpoint. The
research question concerns the effect of this SFT intervention, rather than a search
for optimal hyperparameters. The [earlier draft](SFT_EXPERIMENT_DRAFT.md) records the
discussion; the commands and boundaries below describe the new implementation.

Status: preparation and DGX tokenizer profiling executed on the saved teacher outputs.
Dependency imports and memory/disk preflight passed. The trainer/export paths have
source/static review only: no GPU training, checkpoint reload, merged export or
fine-tuned inference has been verified. The optional dependency ranges are starting
points; the DGX installation records its actual package versions separately.
Actual preparation execution is recorded separately at the end.

## One workflow for pilots and full experiments

```text
Pinned split/teacher plan and explicit batch list
  -> prepare: original packet snapshot + final valid SR -> frozen prompt/completion pairs
  -> profile: pinned tokenizer + complete examples -> response-masked token records
  -> train: BF16 base + language-only LoRA -> periodic full-state checkpoints
  -> export: selected adapter, or explicitly requested merged BF16 model
  -> separately served model -> ordinary translation/reconstruction/evaluation
```

Run commands from the project root. The `prepare` command uses the standard library
and existing project code. Tokenizer profiling and training use the optional training
environment. No command automatically launches the next stage, a model server, a
verbalizer, or a judge.

| File | Responsibility |
| --- | --- |
| `training/common.py` | Paths, strict top-level config keys, hashes and immutable dataset checks |
| `training/prepare.py` | Source/target selection, split isolation, reviews, direct prompt compilation and provenance |
| `training/formatting.py` | Pinned tokenizer, non-thinking generation prefix and exact response loss boundary |
| `training/profile.py` | Tokenized records, lengths, overflows and tokenizer snapshot |
| `training/train.py` | Native Qwen loading, language-only LoRA, standard trainer, state/metrics and stop/resume |
| `training/guard.py` | Linux host RAM/disk watchdog, owned-server locks, CUDA allocator cap and worker shutdown |
| `training/export.py` | Adapter packaging and explicit weight merging |
| `training/__main__.py` | Explicit `prepare`, `profile`, `preflight`, `train`, `export` subcommands |

## Prepare the available teacher data

```powershell
python -B -X utf8 -m training prepare --config configs/training/prepare_theft_v026.json
```

The example selects only `train_001` and `train_002`, preserving their order. The
teacher plan authenticates the complete train/validation/test manifests. Test members
are forbidden. Display labels such as c0001 are not global IDs. Multiple saved runs
for one packet or duplicate judgments require explicit selection, never last-file-wins.

Each included pair requires a terminal completed case, final representation and saved
valid report, a fresh structural check, matching source section IDs/headings/order,
and a packet snapshot equal to the canonical packet authenticated by the split CSV.
Failures and missing/rejected reviews are recorded in exclusions. No repair occurs.

Training defaults to `allow_unreviewed`, matching the silver-data policy: inspect a
varied sample before scaling and preserve unreviewed status. `reviewed_only` is also
available. Validation ALWAYS requires explicit accepted review for the exact SR hash.
A review file is JSONL, referenced by `reviews` in the preparation config:

```json
{"packet_id":"ACTUAL_PACKET_ID","sr_sha256":"SHA256_OF_FINAL_SR_FILE","decision":"accepted","reviewer":"REVIEWER","reason":"SOURCE_TO_SR_REVIEW_FINDINGS"}
```

These are placeholders, not accepted annotations. A `rejected` decision excludes the
target even when unreviewed training outputs are otherwise allowed. Corrected labels
must first have their own traceable accepted source run; this exporter never edits
historical teacher artifacts or guesses a replacement.

The direct prompt compiler receives the original packet, not teacher rewrites or
trees. Current projection supplies element sections and excludes external context.
The example uses few-shot direct v0.12 instructions so prompt style is explicit;
training does not supervise the demonstrations. Final SR JSON is compacted by removing
optional formatting whitespace, preserving strings, IDs, values and array order.

Outputs under `data/sft/theft_v026/prepared/direct_sr_v001/`:

| Artifact | Meaning |
| --- | --- |
| `train.jsonl`, `validation.jsonl` | Packet ID plus prompt messages and one assistant final-SR completion |
| `provenance.jsonl` | Per-pair source/run/target hashes, teacher and student prompts, review status |
| `exclusions.csv`, `exclusions.jsonl` | Attempted cases omitted and their reasons |
| `student_prompt.json` | Frozen instructions and input/serialization convention |
| `config.json`, `manifest.json` | Selection policy, cohort metadata, counts and file hashes |

Prepared versions are immutable: existing destinations are refused. Add later batches
or reviewed validation to a new version and update the training config to reference
it. The initial train-only export is useful for preparation and hardware development;
it does not make a full experiment ready.

## Build a dedicated Spark training environment

Use a GPU-enabled NVIDIA PyTorch container/environment with the required ARM64/GB10
support, following [NVIDIA's Spark playbook](https://build.nvidia.com/spark/unsloth/instructions).
Keep the existing serving environment intact. With PyTorch/CUDA already established:

```bash
python -m pip install -e '.[training]'
```

This installs the standard Transformers/PEFT/TRL path. Unsloth-specific acceleration
is not integrated in this first version; it should not be claimed as an executed
backend. Freeze actual versions after the first authorized compatibility check.
Qwen uses its native `Qwen3_5ForConditionalGeneration` checkpoint layout. All original
parameters, including vision, stay frozen; adapters target only linear modules under
`model.language_model`. Module names and trainable parameter counts are recorded.

Both example configs pin the existing Qwen3.5-9B revision. They use
`work/serving/cache/weights` and `local_files_only:true`; adjust that cache reference
for the actual machine. Profiling loads tokenizer assets only. Training loads weights.
No download is implicit unless the operator explicitly changes local-files policy.

## Profile before spending GPU time

```bash
python -B -X utf8 -m training profile --config configs/training/qwen35_9b_pilot.json
```

This freezes token records and a local tokenizer copy under the configured tokenized
directory. Each example is the pinned template's `enable_thinking:false` generation
prefix, followed by separately encoded final-SR tokens and `<|im_end|>`. The prompt
prefix is masked with -100; the response and end-of-turn token are supervised. This
segmented encoding makes the prompt/response boundary explicit and matches generation
conditioning without relying on template assistant-mask extensions. It is versioned
as `generation_prefix_then_response_then_end_turn_v1`.

Inspect `lengths.jsonl`, the manifest's percentiles, and `overflows.jsonl`. The example
32,768-token ceiling is a profiling candidate, not verified training capacity. No
example is truncated. The default `error` policy writes overflow evidence and marks
the dataset blocked. An explicit `exclude` policy records omissions and permits only
the fitting membership; use that same membership for fair comparisons.

Pilot `train_limit:16` is a deterministic prefix, not a claim of representative
sampling. The DGX profile found lengths 12,082–38,005 tokens, median 21,454. One
example exceeds 32,768. The current pilot explicitly uses `overflow_policy:exclude`
and `qwen9b_pilot_v002`: 15 fitting examples, one recorded exclusion, no truncation.
The earlier blocked profile remains retained as `qwen9b_pilot_v001`; the failed
template-return attempt is retained separately. Full-experiment policy remains
`error`. Reprofiling into an existing directory is refused. Token fit does not yet
establish GPU training capacity.

## DGX launch and resource safeguards

The project is `/home/nano/projects/IndoLegalCaseNL-2-Symbolic`. Training uses
`work/training/environment/bin/python`. Its private package installation reuses the
existing CUDA-enabled serving environment through a `.pth` entry; it does not modify
the serving installation. This is a shared dependency foundation, not a fully
self-contained environment. Freeze evidence is `work/training/environment-20261115.freeze.txt`.
Observed versions: torch 2.13.0+cu130, transformers 5.19.0, trl 1.18.0, peft 0.21.3,
datasets 4.8.5 and accelerate 1.15.0. `pip check` and trainer/model-class imports passed.

The `train` command always launches a supervised worker. Before loading, it requires
64 GiB host `MemAvailable` and 30 GiB free checkpoint disk. It holds the serving
startup/download lock and checks existing lifetime port locks, refusing concurrent
owned serving processes. It cannot exclude unrelated unmanaged GPU programs.

During loading and training it samples host RAM/disk every two seconds. Two samples
below 24 GiB request a stop; below 12 GiB kills the owned worker immediately. Disk
below 30 GiB or unavailable measurements also request stop. A requested stop allows
30 seconds before escalation, then at most another ten seconds before forced kill.
Checkpoint saving is best effort; only a previously complete checkpoint is guaranteed
usable after a forced stop. A second interrupt also forces shutdown. Linux parent-death
protection prevents the worker from continuing if its supervisor exits unexpectedly.

PyTorch's CUDA allocator is capped at 55% of reported device memory, further reduced
if the host reserve requires it. This limits PyTorch CUDA allocations, not all native
or CPU allocations. The GB10 shares RAM between CPU/GPU, so host monitoring remains
essential. Sampling and allocator caps cannot guarantee prevention of every OOM,
driver fault or system failure. No system-wide quota, cache clearing, GPU reset,
automatic retry or intervention in other users' processes is performed. Limits are
configurable under `resources`; they are conservative starting settings, not measured
training-capacity results. The current inference `slm-default` RAM policy is warning
only; this training stop policy is separate.

The first resource pilot is prepared on DGX; do not run `profile` again over its
existing tokenized directory. Start training explicitly:

```bash
cd /home/nano/projects/IndoLegalCaseNL-2-Symbolic
tmux new -s qwen9b-sft-v003
set -o pipefail
work/training/environment/bin/python -B -u -m training train --config configs/training/qwen35_9b_pilot.json 2>&1 | tee work/training/qwen35_9b_pilot_v003.log
```

Detach with Ctrl-B then D; attach with `tmux attach -t qwen9b-sft-v003`. Supervision
measurements/status live under `work/training/supervision/`; checkpoints/metrics live
under the configured `runs/training/qwen35_9b_pilot_v003`. A standalone memory/disk
check is `python -B -m training preflight --config configs/training/qwen35_9b_pilot.json`;
the actual train launcher additionally holds/checks the ownership locks.

## Train, save and resume

```bash
python -B -X utf8 -m training train --config configs/training/qwen35_9b_pilot.json
```

The pilot runs 10 optimizer updates and saves every update, with no validation selection.
It exercises the same trainer as the full config. The full config runs one epoch,
evaluates/saves every 25 updates and selects lowest validation loss. It refuses an
empty reviewed validation set. Both profiles use rank 16, alpha 32, dropout 0,
learning rate 1e-4, AdamW, weight decay .01, linear decay, 5% warm-up, gradient
clipping 1, microbatch 1, accumulation 8, seed 42 and checkpointing enabled. These
are fixed-recipe starting values, not tuned or benchmarked settings. The configuration
keeps a warmup_ratio for readability; trainer_arguments maps it to the installed
Transformers API's fractional warmup_steps (0.05). Trainer arguments are validated
before loading model weights. The failed v001 warmup-argument attempt is retained.

The trainer consumes precomputed labels with no dataset truncation or packing. It
uses the installed TRL SFTTrainer's standard fused NLL, including supervised-token
normalization across accumulated microbatches. Prompt/padding labels stay -100.
The earlier custom native-model loss materialized full vocabulary logits and hit
the CUDA allocator cap on the first batch (failed v002); it has been removed.
The loss objective, training text and memory reserves are unchanged. Failed v001
(warmup argument) and v002 artifacts remain available for diagnosis.

Run artifacts include resolved config, dataset manifest, environment/code hashes,
resolved adapter modules, metrics, peak allocated/reserved CUDA memory, status and
selection records. Library checkpoints live under `checkpoints/checkpoint-N` and
contain adapter weights, optimizer, scheduler, trainer progress and RNG state.
No external judge/verbalizer calls occur in training or loss evaluation.

First Ctrl-C/SIGTERM requests stop at the next optimizer-update boundary, with a
checkpoint and validation if configured. The supervisor's grace timeout can force
termination before that boundary/save completes. A second interrupt is immediate
and can lose unsaved work. Native library/model failures may also leave only the preceding
checkpoint. `latest_checkpoint.json` identifies the last completed save; the selected
best-loss checkpoint can differ. GPU memory figures exclude system/page-cache use.

For exact resume, set `run.resume_from_checkpoint` to a COMPLETE checkpoint within
the same run and invoke `train` again. Dataset, settings, code and package versions
must match. Do not extend `max_steps`, change the data or change LoRA settings through
this mode. The completed run's metrics and original setup remain recorded.

For new cases or a different training budget, use a fresh config/output and
`run.initialize_adapter` pointing to a previously exported adapter. The same base
revision and adapter structure are required. This starts a new optimizer/scheduler
and records parent hashes. Mix prior and new training examples when appropriate;
it is not equivalent to uninterrupted full-pool training. Export directories alone
are not exact-resume checkpoints.

## Export and use the selected weights

Adapter packaging uses no model forward pass:

```bash
python -B -X utf8 -m training export --run runs/training/qwen35_9b_pilot_v003 --output work/training/exports/qwen35_9b_pilot_adapter
```

Without `--checkpoint`, export uses the run's selection record. A pilot selects its
last checkpoint for diagnostics only. The export contains adapter weights/config,
tokenizer/template, prompt, setup/provenance and file hashes. It needs the exact base
model to run. Its manifest explicitly records inference as unverified.

Optional merged BF16 export loads weights and requires available CUDA capacity:

```bash
python -B -X utf8 -m training export --run runs/training/qwen35_9b_pilot_v003 --output work/training/exports/qwen35_9b_pilot_merged --merge
```

Merging writes full model shards; it is a distinct storage/resource operation. Keep
the adapter and full training checkpoints. An export is not a resume checkpoint.

The current owned serving supervisor still validates registered Hub checkpoints;
it does not yet launch local merged/adapter exports. A separate compatible server
can expose the export through the existing chat endpoint. No inference or evaluation
is triggered by export. Local artifact serving and adapter-versus-merged equivalence
verification remain explicit follow-up integration work.

## Verification and references

Ruff static checks passed for `training/`. DGX dependency installation, imports,
tokenizer-only profiling and memory/disk preflight ran. No automated tests, model
forward/backward passes or GPU training runs were performed. Preparation imported the existing
packet/prompt/schema code and compiled real direct prompts as part of the authorized
data export. Structural export eligibility is not semantic gold.

On 15 November 2026, the prepare command above materialized `direct_sr_v001` from
the two existing teacher batches: 117 train pairs, zero validation pairs and 33
exclusions (`case_not_completed`). Every exported target is `unreviewed_silver`.
The frozen conversations use direct prompt v0.12 and are about 10 MB including
provenance. No teacher outputs or original packets were changed. Review and create
a new prepared version with validation references before a full training run.

- Hugging Face. *TRL SFTTrainer*: pretokenized labels and skipped dataset preparation.
  [Documentation](https://huggingface.co/docs/trl/sft_trainer).
- Hugging Face. *PEFT checkpoint format*: adapter storage and merging.
  [Documentation](https://huggingface.co/docs/peft/developer_guides/checkpoint).
- PyTorch. *CUDA allocator fraction*: allocation cap scope and OOM behavior.
  [Documentation](https://docs.pytorch.org/docs/stable/generated/torch.cuda.memory.set_per_process_memory_fraction.html).
- NVIDIA. *Fine-Tune Faster with Unsloth*: Spark environment starting point, not the
  training backend implemented here. [Playbook](https://build.nvidia.com/spark/unsloth/instructions).
- Schulman, John, et al. (2025). *LoRA Without Regret*. Thinking Machines Lab.
  [Report](https://thinkingmachines.ai/blog/lora/).
