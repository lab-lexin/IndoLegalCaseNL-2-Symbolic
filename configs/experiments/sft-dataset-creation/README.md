# SFT silver dataset creation

Prepare teacher translations from the existing theft split. These are candidate
silver outputs for later review/export, not an automatically accepted SFT dataset.

## Selection and batches

plan.json is the preparation input: pinned train/validation/test CSVs, batch sizes
and the common teacher settings. Preserve the existing seeded CSV order; do not
resplit or reshuffle. The test CSV is read only to guard split separation.

| Config | Original split rows | Cases |
| --- | --- | --- |
| batches/train_001.json | Train 1-50 | 50 |
| batches/train_002.json through train_017.json | Train 51-1650 | 100 each |
| batches/train_018.json | Train 1651-1656 | 6 |
| batches/validation_all.json | Validation 1-207 | 207 |

Every generated batch is an ordinary run_experiment.py config. Concurrency is 4:
at most four independent cases/requests are active; each case keeps its five stages
in sequence. A completed case frees a worker for the next selected case. There is no
automatic queue: launching one batch does not launch the next. The validation
batch includes both the selected 100 and remainder 107; neither is training data.

Regenerate only into fresh batch/data paths after changing a plan:

~~~powershell
python -B -X utf8 scripts/prepare_sft_dataset_creation.py --plan configs/experiments/sft-dataset-creation/plan.json
~~~

Preparation loads no credentials and makes no model calls. It refuses existing
generated paths. Packet/source checks remain part of the normal experiment runner.

## Teacher settings

DeepSeek deepseek/deepseek-v4.1-flash-1017 through OpenRouter, pinned to the standard
deepinfra/fp8 route with no provider fallback. The local model/ profiles isolate
these settings from older experiment profiles. Credentials come from the explicitly
supplied .env.local via OPENROUTER_API_KEY.

Five-call staged translation, few-shot, schema output, temperature 1.0, reasoning
none except low for unpacking. Requested output cap: 262144 tokens per call;
this is the existing numerical OpenRouter allowance, not a guarantee that every
request has that much available context. Request timeout is 7200 seconds (two hours), idle
timeout 180 seconds, up to three technical HTTP attempts under the existing policy.

Correction, reconstruction and judging are off. Observation records consumable
errors through final candidate construction; unusable structures can still stop a
case. Cases continue within the selected batch, with concurrency four. Any
error-bearing SR remains an unaccepted candidate, not an accepted training target.

## Run one batch

Start with the initial fifty:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation/batches/train_001.json --env-file .env.local
~~~

After inspecting that batch, run later batches explicitly:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation/batches/train_002.json --env-file .env.local
~~~

Validation is independent:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation/batches/validation_all.json --env-file .env.local
~~~

## Outputs under data

~~~text
data/sft/theft_v026/
  batches.csv                  config/manifest paths, ranges, counts and hashes
  manifests/                   exact batch selections; original IDs/hashes retained
    train_001.csv
    ...
    validation_all.csv
  silver_generation/           created only when a batch actually runs
    train_001/
      experiment.json
      summary.json
      cases/c0001/<run-id>/
        01_inputs/
        02_translation/
        05_final/
        run.json
    ...
    validation_all/
~~~

Each case retains the standard full translation-stage evidence. Accepted cores are
05_final/representation.json; diagnostic candidates have candidate.json and
candidate_validation.json. c0001 starts again inside each batch; the batch index
and retained packet IDs distinguish cases across batches. Existing output roots
are refused; rerunning the same command is not a resume/retry operation.

For concurrent runs, Ctrl-C stops new case dispatch and lets already-active
cases finish; it does not forcibly terminate their requests or remaining stages.

The runtime records actual prompt versions and hashes; this plan starts from staged
0.26. If the teacher protocol changes, prepare a separately named cohort rather
than silently treating mixed protocols as identical. Structural acceptance still
needs source-faithfulness review before SFT export. No training, label-quality
evaluation or JSONL export is implemented by these batch configs.


## Runaway generation guards

New processes stop a request after 256 consecutive whitespace characters
(outside quoted strings for JSON output, anywhere in reasoning). Ordinary JSON
formatting is allowed; an empty line is not itself an error. A second guard detects
short exact patterns repeated at least 32 times and spanning at least 256
non-whitespace characters. It ignores whitespace for comparison so padding cannot
hide repeated and/object fragments. Both channels are inspected independently
across streaming chunks, with bounded detector memory.

These are configurable operational heuristics, not proofs that text is invalid.
Very repetitive legitimate content may require tuning. stream_guard in the
connection profile can disable the guards or override their limits. No prompt,
schema, token cap or reasoning setting is changed by this mechanism.

Abort categories are degenerate_whitespace and degenerate_repetition. The partial
SSE/output/reasoning and stop details are retained. The connection is closed,
provider cancellation is not treated as confirmed, and final token usage may be
unavailable. No automatic retry or partial-JSON repair is attempted. The affected
case stops dependent stages; other cases continue under stop_on_failure:false.

Already-running processes retain their loaded code/settings. Ctrl-C on concurrent
runs drains active cases and therefore does not force-stop a runaway active stream.


## Observe the improved ETA without restarting generation

Open a separate terminal from the project folder:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --watch data/sft/theft_v026/silver_generation/train_001 --progress plain
~~~

This loads the updated observer and reads the current artifacts only. It does not
restart cases or change the running process. Ctrl-C in this watch terminal stops
the observer only. The batch ETA is an approximate forecast of all terminal case
outcomes, with a central estimate, empirical range and explicit tail/fallback notes.
Source characters are known input volume; future output/reasoning token counts
are unknown. See docs/CODEBASE.md for the method and its limits.
