# RQ3: effect of supervised fine-tuning on direct SR translation

Use the same selected test100 as the prior SLM/workflow experiments. This is a
translation-only run; reconstruction and judging remain separate. Cases already
inspected during development are exploratory evaluation, not an untouched holdout.

## Configurations

| File | Weights |
| --- | --- |
| sft303_direct_test100.json | Checkpoint-38 from the completed 303-pair SFT run, merged into the pinned BF16 base. |
| base_direct_test100.json | Original pinned Qwen3.5-9B; optional matched control. |

Both use the usual Qwen inference setup: direct v0.12, few-shot, schema output,
observation, no correction, temperature 0.7, thinking off, seed 42, top-p 0.8,
top-k 20, min-p 0, presence penalty 1.5, repetition penalty 1, concurrency 8 and
resumable execution. Generation controls are qwen35_non_thinking.json.
The serving context remains 262144 tokens. Each call uses the context remaining
after the serialized prompt, with streaming degeneration guards enabled.
The dedicated serving/rq3 profiles copy the usual BF16/compiled Qwen profile,
including 16 GiB KV cache, eight sequences, port 8010 and low-memory warning
policy. Validation5 pilot configs and their 64k/greedy profiles are unchanged.

The tuned model uses configs/serving/rq3/qwen35_9b_sft303.json. Its local_export
pins work/training/exports/qwen35_9b_completed5_merged_v001 and manifest SHA256
6391da68a282dd7e09578980fc7837dc711c27974c722506b8b51e4ff6071eae.
Serving verifies the export identity/file hashes before loading. Selection was
last_checkpoint_no_validation, not best validation performance.

## Launch options

From the DGX project directory, the tuned-only plan loads the model, runs 100 cases,
then stops its server:

```bash
./work/serving/environments/vllm032/bin/python scripts/run_experiment_plan.py \
  --config configs/experiment_plans/rq3/qwen35_9b_sft303_test100.json \
  --run-id rq3-qwen9b-sft303-test100-20261118-003
```

For a matched comparison, instead use:

```bash
./work/serving/environments/vllm032/bin/python scripts/run_experiment_plan.py \
  --config configs/experiment_plans/rq3/base_vs_sft303_test100.json \
  --run-id rq3-qwen9b-base-vs-sft303-test100-20261118-003
```

The paired plan runs the base first, shuts it down, then loads and runs SFT303.
Only one model is served at a time. Choose one plan; separate plan IDs do not
automatically reuse results from each other. Each plan binds its own endpoint
and overrides the standalone experiment IDs in saved config copies.

The paired plan holds inference settings and stopping rules fixed across both
models. Historical baseline comparisons need to account for the changed guards.
The new -003 run IDs start fresh under this policy.

Both plans are continuable. Repeat the exact command/run ID with unchanged
code/config/data to skip terminal cases and replay completed calls. An interrupted
direct call restarts from its beginning. Terminal validation/degeneration/output
limit failures are retained rather than retried. Previous training/checkpoints,
pilot results and old SLM experiments are not overwritten.

Outputs are under runs/evaluation/<run-id>_<model-id>_01.
Plan records/logs are under work/experiment_plans/<run-id>/.
Add --plan-only to preview without starting a server or making model calls.

## Preparation evidence

The DGX training status and merged-export manifest were inspected: training is
completed at update 38 and the export manifest matches the serving profile.
The five-case c8 validation run finished with five failed cases. The revised
100-case configurations with the new stopping policy are prepared separately.
