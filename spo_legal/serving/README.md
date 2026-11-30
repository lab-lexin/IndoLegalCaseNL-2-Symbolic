# Model serving and shared experiment execution

## Select the fine-tuned Qwen3.5-9B

For the existing eight-case throughput setup, choose the `_c8` variants:
`configs/experiment_plans/sft/qwen35_9b_sft303_validation5_c8.json` (tuned only), or
`base_vs_sft303_validation5_c8.json` (paired). Their serving profiles use max_num_seqs=8
and the experiments use concurrency=8. Compiled execution, 16 GiB KV cache, 1024-token
prefill budget and two CPU threads match the current Qwen 9B SLM/RQ2 profiles.
The matched 64k context, greedy controls and low-memory stop policy remain intact.
Five selected cases can occupy at most five of the eight slots. Eight is the existing
operational configuration, not a newly benchmarked optimum for the tuned model.

The active `sft303-validation5-002` launch was already using the one-slot configs;
those files are preserved so its source/resume contract is not changed underneath it.
New concurrency requires a new server launch and fresh run ID after the current
run has stopped. For example:

```bash
work/serving/environments/vllm032/bin/python -B scripts/run_experiment_plan.py --config configs/experiment_plans/sft/qwen35_9b_sft303_validation5_c8.json --run-id sft303-validation5-c8-001
```

`configs/serving/sft/qwen35_9b_sft303.json` serves the merged BF16 export from
checkpoint-38 of the 303-pair run. The original adapter and training checkpoints
are preserved. `model.repository`/`revision` identify the base; optional
`model.local_export` selects the actual local merged weights using a project-relative
path and a pinned export-manifest SHA256. The served name is `spo-qwen35-9b-sft303`.

Before allocating the engine, the supervisor checks the manifest hash, merged-BF16
kind, base identity, every exported file hash and complete shard inventory. Hashing
streams shards through small buffers. A raw adapter directory is rejected: run
`python -m training export --merge` first. `download` refuses a local-export profile;
it cannot reconstruct fine-tuned weights by downloading the base checkpoint.

Connection records include the verified local artifact, source checkpoint and
manifest hash. A base-only connection is not a connection to the tuned model.
The client identity stays string-valued: local_export_path,
local_export_manifest_sha256, local_export_kind and source_checkpoint. These four
fields are validated together; arbitrary nested metadata is not accepted. The first
SFT launch reached a ready server but was rejected by the older client identity
contract before translation. That failed run is preserved; use a fresh run ID after
updating executable code rather than editing an archived resume fingerprint.
Resource/ownership guards, authentication and ordinary experiment execution remain
the same. No runtime LoRA injection or dependency upgrade is introduced.

Prepared plans, run from the project root on DGX:

```bash
# Fine-tuned model only, five frozen validation cases.
work/serving/environments/vllm032/bin/python -B scripts/run_experiment_plan.py --config configs/experiment_plans/sft/qwen35_9b_sft303_validation5.json --run-id sft303-validation5-001

# Sequential base-versus-tuned comparison on the exact same cases.
work/serving/environments/vllm032/bin/python -B scripts/run_experiment_plan.py --config configs/experiment_plans/sft/base_vs_sft303_validation5.json --run-id base-vs-sft303-validation5-001
```

Add `--plan-only` to validate the real config/selection without starting services.
Use a fresh run ID for a new experiment. Plans own startup, connection binding and
shutdown; no manual edits to credentials or generated connections are needed.
The individual experiments under `configs/experiments/sft-inference/` can also use
an explicitly exported connection from the matching profile. `connection_config`
there is a destination to bind, not a pre-existing live service.

Both comparison profiles use 64k combined context, one sequence/concurrent case,
16 GiB KV pool, and a stop policy below the RAM reserve. Both direct few-shot runs
use temperature zero, thinking off, seed 42, no correction/reconstruction/judge and
the remaining-context output allowance. The five cases are the first five in the
existing validation100 CSV order, frozen under data/sft/theft_v026/inference/.
This is a development selection, not a representative sample or the final test set.
Future contexts/sampling/selection can be changed through ordinary configs.

Prepared and artifact-verified only: no server startup, generation, semantic
evaluation or adapter-versus-merged output-equivalence check has been performed.

Serving loads a checkpoint and exposes an authenticated chat endpoint. Translation,
correction and reconstruction use that endpoint through `models/adapters/chat_endpoint/`
and the ordinary `execution/` runner. Serving contains no legal prompts or SR acceptance
rules. Calling Gemini does not require vLLM, PyTorch or a GPU.

For the current one-model SLM workflow, start with the
[model/pipeline configurations and launch guide](../../configs/experiments/slm-default/README.md).
Those new profiles use fixed concurrency 4, native checkpoint context limits,
remaining-context output budgets and warning-only runtime RAM
handling. Older profiles below retain their original automatic-stop policy unless
explicitly configured otherwise. Adaptive dispatch is separate and not implemented.

The 28 October integration is implemented and reviewed statically only. The earlier
Qwen 4B pilot established that the original environment could serve/generate on Spark;
it does not verify this new adapter or the refactored launch path. No deployment,
installation, model call, fixture execution or automated test accompanied this change.

## Choose the configuration

| Configuration | Responsibility |
| --- | --- |
| `configs/serving/*_bf16.json` | Pinned Qwen 4B/9B, Gemma E4B or SEA-LION E2B weights, parser, device, context, memory and resource guard settings. |
| `configs/serving/qwen35_4b_bf16_concurrent.json` | Experimental two-sequence Qwen 4B profile, with a 4 GiB KV pool and the same context, precision and checkpoint. Not runtime-verified. |
| A connection file | Endpoint, served model, credential reference, declared capabilities and model/launch identity. |
| `configs/generation/qwen35_thinking.json` or `qwen35_non_thinking.json` | Explicit thinking and sampling controls for experiment calls. |
| `configs/generation/gemma4_thinking.json` or `gemma4_non_thinking.json` | Gemma-family controls, shared by Gemma E4B and SEA-LION E2B. |
| Experiment JSON or existing run flags | Packet selection, direct/staged procedure, prompt style, temperature, output ceiling, timeout, correction and requested reconstruction. |

The project-wide launcher now references these existing connection and generation
files through `configs/experiments/`. See the
[experiment configuration guide](../../docs/EXPERIMENT_SYSTEM_PLAN.md#implemented-experiment-configuration-and-launcher).
Serving remains an independent operation. One selected endpoint currently serves all
requested model stages in a run; different providers per stage are not implemented.

These editable configs live in the project checkout. For an installed wheel outside
the checkout, provide copied configuration paths explicitly. Default serving profiles
cover the four BF16 checkpoints below; the optional pinned merged-export path above
adds fine-tuned weights without runtime LoRA injection. The HTTP adapter can call a separately served compatible
model when its connection describes the actual supported controls and identity.

## Select a comparison model

The 29 October extension adds local launch configuration for all four selected models.
Gemma/SEA-LION launch and generation have not been verified on the DGX. The same pinned
vLLM 0.32.0 environment is used; no dependency upgrade or new backend is introduced.

| Serving config in `configs/serving/` | Served name | Parser | Sequences / KV pool | Minimum available RAM before start |
| --- | --- | --- | --- | --- |
| `qwen35_4b_bf16.json` | `spo-qwen35-4b` | `qwen3` | 1 / 2 GiB | 32 GiB |
| `qwen35_4b_bf16_concurrent.json` | `spo-qwen35-4b` | `qwen3` | 2 / 4 GiB | 32 GiB |
| `qwen35_9b_bf16.json` | `spo-qwen35-9b` | `qwen3` | 2 / 4 GiB | 48 GiB |
| `gemma4_e4b_bf16.json` | `spo-gemma4-e4b` | `gemma4` | 2 / 4 GiB | 48 GiB |
| `sea_lion45_e2b_bf16.json` | `spo-sea-lion45-e2b` | `gemma4` | 2 / 4 GiB | 40 GiB |

All profiles use BF16, 32,768 total context tokens, chunked prefill with a 1,024-token
iteration budget, and eager execution. The 9B profile now has two sequences and a 4 GiB
KV pool; existing 4B capacities are unchanged. These are editable starting settings,
not measured capacity/performance guarantees. Resource watermarks are best-effort
checks, not memory reservations. These baseline profiles use the same port and are
alternatives. The separate dual-model profiles below use different ports.

`server.reasoning_parser` is explicit and checked against the selected model family.
Older Qwen version-2 profiles without it retain `qwen3`. Both families accept the
adapter's `chat_template_kwargs.enable_thinking`. The launcher uses the pinned
checkpoint's own template; cache checks require a template as well as the tokenizer
and weight files. Gemma also requires its supplied generation config, which carries
additional EOS IDs. The pinned Qwen 9B does not supply this file and does not require
it. No shared replacement template is installed.
The exported connection records the parser with the model/revision identity.

On the existing DGX, these profiles reuse the previously downloaded native snapshots
under `work/serving/cache/weights/`, including SEA-LION's original Safetensors rather
than GGUF. Keep the existing workspace link and environment. If the cache check fails,
finish acquisition separately before serving; there is no automatic network fallback.

Choose the matching pair below. The launch names are fresh examples; change both
paths and the experiment's connection reference for another launch.

| Model | `MODEL_PROFILE` | `MODEL_LAUNCH` | Pilot config under `configs/experiments/slm-default/` |
| --- | --- | --- | --- |
| Qwen 9B | `qwen35_9b_bf16` | `qwen35-9b-001` | `qwen35_9b/pilots/qwen35_9b_direct.example.json` |
| Gemma E4B | `gemma4_e4b_bf16` | `gemma4-e4b-001` | `gemma4_e4b/pilots/gemma4_e4b_direct.example.json` |
| SEA-LION E2B | `sea_lion45_e2b_bf16` | `sea-lion45-e2b-001` | `sea_lion45_e2b/pilots/sea_lion45_e2b_direct.example.json` |

For example, inside a DGX tmux terminal from the project root, after the previous
owned server has been shut down through its normal `stop` command:

```bash
ENGINE_PYTHON="$PWD/work/serving/environments/vllm032/bin/python"
MODEL_PROFILE="gemma4_e4b_bf16"
MODEL_LAUNCH="gemma4-e4b-001"

"$ENGINE_PYTHON" scripts/start_model.py \
  --config "configs/serving/$MODEL_PROFILE.json" \
  --run-dir "work/serving/servers/$MODEL_LAUNCH" \
  --connection-output "work/serving/connections/$MODEL_LAUNCH.json"
```

After readiness, a separate terminal can use the matching experiment JSON with
`scripts/run_experiment.py --config ...`. The examples use the existing staged
development packet manifest, direct few-shot translation, schema output, concurrency
2, a 16,384-token output ceiling and a 7,200-second request deadline. Correction and
reconstruction are disabled. Review packet selection and use a fresh experiment ID
before running. No example starts the model server automatically.

The Gemma-family generation files use top-p 0.95, top-k 64, repetition penalty 1.0,
presence penalty 0.0 and seed 42. Their example experiments set temperature 1.0.
These sampling starting points follow the pinned checkpoints' generation configs;
they are not tuned for legal SR. Qwen examples retain their own sampling settings
and temperature 0.7. Thinking is disabled in the examples; select the corresponding
`thinking` file to enable it. The output allowance then includes reasoning and final
answer tokens. A seed is recorded, not a guarantee of identical GPU outputs.

References: [vLLM 0.32 reasoning parsers and thinking controls](https://docs.vllm.ai/en/v0.32.0/features/reasoning_outputs/),
[pinned Gemma E4B generation config](https://huggingface.co/google/gemma-4-E4B-it/blob/ee0ef6023621cff504d758262d4e04895a5af4a2/generation_config.json),
[pinned SEA-LION generation config](https://huggingface.co/aisingapore/Gemma-SEA-LION-v4.5-E2B-IT/blob/c028f609f6f84dd0e9b669dad9dc1f9fd61b8bed/generation_config.json).

## One-case eager versus compiled comparison

The 5 November preparation compares Qwen 3.5 9B on Sukoharjo using the current staged
v0.18 pipeline. The teacher/student training design is unchanged; this is a serving
performance experiment. Run the two conditions sequentially on an otherwise idle
GPU. Hosting both copies together would confound the per-request speed comparison.

`configs/serving/qwen35_9b_bf16_eager_bench.json` and
`qwen35_9b_bf16_compiled_bench.json` differ only in `enforce_eager` (`true` versus
`false`). Both reuse the same pinned BF16 checkpoint, port 8014, one sequence, 64K
context, 8 GiB KV pool, 1,024-token scheduling budget, two CPU library threads and
one-hour startup allowance. Prefix caching stays disabled. The candidate permits
vLLM's supported compilation/CUDA-graph path; verify actual activation in its engine
log. A first compilation can make startup slower; report startup separately from
request generation. Cached compiler artifacts remain under the existing workspace.

The matching experiment configs are
`configs/experiments/slm-default/qwen35_9b/pilots/staged_v018_qwen9b_sukoharjo_eager.json` and
`staged_v018_qwen9b_sukoharjo_compiled.json`. Both select the same one-case manifest,
few-shot/schema translation, non-thinking Qwen generation profile, temperature 0.7,
seed 42, a 32K output ceiling and concurrency 1. Correction, reconstruction and judging
are disabled. Each has fresh independent server, connection and case-output paths.

On the DGX, start the eager condition from the project root:

```bash
cd "$HOME/projects/IndoLegalCaseNL-2-Symbolic"
ENGINE_PYTHON="$PWD/work/serving/environments/vllm032/bin/python"
Q9B_MODE=eager
Q9B_LAUNCH="qwen9b-${Q9B_MODE}-20261105-001"

tmux new-session -s "spo-q9b-${Q9B_MODE}-bench" -c "$PWD" \
  "$ENGINE_PYTHON" scripts/start_model.py \
  --config "configs/serving/qwen35_9b_bf16_${Q9B_MODE}_bench.json" \
  --run-dir "work/serving/servers/$Q9B_LAUNCH" \
  --connection-output "work/serving/connections/$Q9B_LAUNCH.json"
```

Wait for `ready`, then Ctrl-b followed by d detaches to the original shell. Submit
the case there (or define the same variables again in a separate SSH terminal):

```bash
"$ENGINE_PYTHON" scripts/run_experiment.py \
  --config "configs/experiments/slm-default/qwen35_9b/pilots/staged_v018_qwen9b_sukoharjo_${Q9B_MODE}.json"
```

Wait until the case command has returned and its output is recorded, including any
validation failure. Then stop that server and wait for status `stopped`:

```bash
"$ENGINE_PYTHON" -m spo_legal.serving stop \
  --run-dir "work/serving/servers/$Q9B_LAUNCH"

"$ENGINE_PYTHON" -m spo_legal.serving status \
  --run-dir "work/serving/servers/$Q9B_LAUNCH" --watch
```

Ctrl-C ends the monitor. Repeat the launch/run/stop sequence with `Q9B_MODE=compiled`
and `Q9B_LAUNCH="qwen9b-compiled-20261105-002"`. The compiled experiment config now
selects this fresh retry connection: its earlier `001` launch failed the port check
before loading a model and remains preserved. The two profiles use the same
port to prevent the two benchmark engines overlapping. Do not run other model
workloads during either condition. For a retry, choose fresh server/connection names
and matching experiment references/IDs; existing evidence is never overwritten.

Results are `runs/development/v18-q9b-suko-eager-20261105-001/` and
`runs/development/v18-q9b-suko-compiled-20261105-002/`. Inspect stage metadata for
first-output delay, wall time, actual output tokens and finish reason; server records
contain aggregate throughput, memory and preemptions. Generation rate derived from
`(output_tokens - 1) / (wall_seconds - first_output_seconds)` is an approximation
including end-of-response/recording overhead, not a per-token latency distribution.
The initial entities call has identical model inputs across conditions. Later inputs
can diverge if model outputs differ, so compare saved request hashes and actual token
counts before attributing a stage or full-case time difference to the execution mode.
A single case is a pilot, not a stable speedup estimate or semantic acceptance.

Only configuration/data/source deployment is prepared by the agent; servers and model
calls are started by the user. No automatic retry, extra warmup generation, prompt
changes or final-output repair is introduced by this comparison.

Reference: [vLLM eager execution versus compiled/CUDA-graph startup and decoding](https://docs.vllm.ai/en/v0.32.0/configuration/optimization/).

The port preflight uses `SO_REUSEADDR` to allow normal restarts while connections
from a stopped listener remain in TCP `TIME_WAIT`. A live conflicting listener
still fails the bind check; no `SO_REUSEPORT` sharing is enabled. Failed checks retain
the host, port and OS error number in `server.json`. The probe is closed before vLLM
binds, so it is a preflight check rather than a reservation. See
[Python socket restart behavior](https://docs.python.org/3.12/library/socket.html#example).

## Two models with the current staged pipeline

To prepare two additional servers alongside the pair below, use
`bash scripts/start_sea_lion.sh <fresh-name>` for SEA-LION on port 8013 and
`bash scripts/start_qwen4b.sh <fresh-name>` for Qwen 4B on port 8010. These start
only the existing serving supervisor, in the foreground; use separate tmux sessions
to keep them running. Omit the name for an automatically generated one. Each prints
its run directory and connection file. Wait for one server to be ready before
starting the next, because startup is serialized. Each script selects a dedicated
profile in the codebase: `configs/serving/sea_lion45_e2b_bf16_multi.json` or
`configs/serving/qwen35_4b_bf16_multi.json`. Both require 48 GiB available before
startup and retain a 24 GiB running memory watermark. Their context limits are
32,768 tokens, with two sequences and 4 GiB KV cache each. These configs are authored
locally and deployed with the scripts; no remote config-generation step is required.
The baseline profiles remain separate. Four-server capacity and these launch paths
are not yet runtime-verified; monitor actual memory before and during use.

From the DGX project root, start one at a time in separate tmux sessions:

```bash
tmux new-session -s spo-qwen4b -c "$PWD" \
  bash scripts/start_qwen4b.sh qwen4b-extra-001
```

Wait for `ready`, then detach with Ctrl-b followed by d before starting SEA-LION:

```bash
tmux new-session -s spo-sealion -c "$PWD" \
  bash scripts/start_sea_lion.sh sea-lion-extra-001
```

These fixed names are examples for a first launch; use fresh names for a retry, or
omit the script's name argument to generate one automatically. Connection files are
published to `work/serving/connections/<launch-name>.json` after readiness. These
commands serve models only and do not submit translation requests.

The 4 November setup uses Qwen 3.5 9B and Gemma 4 E4B on separate loopback ports.
They share the existing private environment and immutable weight cache, with separate
server/connection records and experiment outputs. Each experiment runs Bondowoso and
Sukoharjo from `data/development/staged/manifests/v013_two_theft.json` through the
current staged pipeline (v0.15 at preparation): entities, references, division,
unpacking and encoding, followed by deterministic SR assembly.

| Model | Serving config in `configs/serving/` | Port | Launch name |
| --- | --- | --- | --- |
| Qwen 9B | `qwen35_9b_bf16_dual.json` | 8011 | `qwen9b-v015-20261104-001` |
| Gemma E4B | `gemma4_e4b_bf16_dual.json` | 8012 | `gemma4-v015-20261104-001` |

Both dual profiles use BF16, 65,536 total context tokens, 8 GiB explicit KV cache,
two sequences, a 1,024-token iteration budget and eager execution. Before each load,
at least 64 GiB of system RAM must be available; the running guard stops its own
engine after three samples below 24 GiB. These limits are best-effort checks, not
reservations or a measured combined capacity guarantee. KV bytes set the cache pool;
`gpu_memory_utilization: 0.35` is not an additional total-memory cap when KV bytes are
explicit. CPU threads remain two per engine.

Serving holds a lifetime lock per port under `work/serving/locks/`. The existing
`serve.lock` serializes model startup and the single-checkpoint download command.
A server releases that startup lock only after readiness and connection publication;
its port lock stays held until its engine has been shut down. Start the second model
after the first is ready. Simultaneous startup is refused rather than queued. An old
supervisor using the previous lifetime workspace lock must finish before the updated
launcher can start a model. Status and stop always select one recorded launch.

On the DGX, from the project root, start Qwen in a detached tmux session:

```bash
cd "$HOME/projects/IndoLegalCaseNL-2-Symbolic"
ENGINE_PYTHON="$PWD/work/serving/environments/vllm032/bin/python"

tmux new-session -d -s spo-qwen9b-v15 -c "$PWD" \
  "$ENGINE_PYTHON scripts/start_model.py --config configs/serving/qwen35_9b_bf16_dual.json --run-dir work/serving/servers/qwen9b-v015-20261104-001 --connection-output work/serving/connections/qwen9b-v015-20261104-001.json"

"$ENGINE_PYTHON" -m spo_legal.serving status \
  --run-dir work/serving/servers/qwen9b-v015-20261104-001 --watch
```

After status is `ready`, Ctrl-C ends only the monitor. Start Gemma:

```bash
tmux new-session -d -s spo-gemma4-v15 -c "$PWD" \
  "$ENGINE_PYTHON scripts/start_model.py --config configs/serving/gemma4_e4b_bf16_dual.json --run-dir work/serving/servers/gemma4-v015-20261104-001 --connection-output work/serving/connections/gemma4-v015-20261104-001.json"

"$ENGINE_PYTHON" -m spo_legal.serving status \
  --run-dir work/serving/servers/gemma4-v015-20261104-001 --watch
```

If `status` briefly reports an unreadable JSON file immediately after the detached
launch, repeat it once the supervisor has created `server.json`. If the tmux session
has exited, inspect that launch's `server.json` and `engine.log` before retrying.
Use fresh launch/connection names for a retry and update the experiment reference.

Once both are ready, start the two experiments. These commands submit model calls:

```bash
tmux new-session -d -s spo-qwen9b-cases-v15 -c "$PWD" \
  "$ENGINE_PYTHON scripts/run_experiment.py --config configs/experiments/slm-default/qwen35_9b/pilots/staged_v015_qwen35_9b_two_theft.json"

tmux new-session -d -s spo-gemma4-cases-v15 -c "$PWD" \
  "$ENGINE_PYTHON scripts/run_experiment.py --config configs/experiments/slm-default/gemma4_e4b/pilots/staged_v015_gemma4_e4b_two_theft.json"
```

Each experiment has concurrency 2, thinking disabled, a 32,768-token output ceiling
per stage, and a 14,400-second request deadline. Qwen uses temperature 0.7 and its own
sampling profile; Gemma uses temperature 1.0 and its Gemma profile. Correction,
reconstruction and semantic judging are disabled. Failure ends that case's invalid
dependency chain while the other case may continue; uncertain transport termination
still follows the shared controller's halt policy. No automatic semantic repair,
schema fallback or resume is added.

Outputs are saved separately under:

```text
runs/development/v15-q9b-two-20261104-001/
runs/development/v15-g4b-two-20261104-001/
```

`watch -n 5 'cat runs/development/v15-q9b-two-20261104-001/summary.json'` follows one
experiment; substitute the Gemma directory for the other. Attach to a live session
with `tmux attach -t spo-qwen9b-cases-v15` or `spo-gemma4-cases-v15`. The summaries
record active/not-run cases, completed cases and usage; per-stage transport records
preserve streamed output, progress and errors. Elapsed totals update on completion,
so they are not a live ETA. Both servers share the GPU; these timings measure that
combined workload rather than isolated model speed. Ending an experiment does not
stop its server. Use `python -m spo_legal.serving stop --run-dir ...` with the selected
server directory when it is no longer needed.

Preparation and deployment do not start either model or experiment. The dual-model
path has source/static verification only until the user starts it on the DGX.

## Four-model hosting-only trial

`configs/serving/sea_lion45_e2b_bf16_hosting_test.json` is an explicit opt-in for
loading SEA-LION alongside the three already loaded models. It lowers only the
startup available-RAM threshold from 48 to 40 GiB; the 24 GiB running watermark,
BF16 weights, 32K context, two sequences and 4 GiB KV pool stay unchanged. The
baseline and multi-model profiles retain their normal thresholds. Idle serving
still allocates model weights and KV memory. This trial does not establish capacity
for four simultaneous inference workloads.

From the DGX project root, use a fresh launch name; do not reuse a failed directory:

```bash
ENGINE_PYTHON="$PWD/work/serving/environments/vllm032/bin/python"
tmux new-session -s spo-sealion-hosting-test -c "$PWD" \
  "$ENGINE_PYTHON" scripts/start_model.py \
  --config configs/serving/sea_lion45_e2b_bf16_hosting_test.json \
  --run-dir work/serving/servers/sea-lion-hosting-test-001 \
  --connection-output work/serving/connections/sea-lion-hosting-test-001.json
```

Wait for readiness and inspect available RAM. This command serves the model only;
it sends no translation requests. Use a new name for another attempt. Preparation
does not start or restart any server.

## Start serving with its own configuration

Put the complete updated project source on the serving machine before using these
commands. Run Linux commands from the project root. Runtime files belong under the
ignored `work/serving/` workspace, outside the Python package:

```text
work/serving/
  environments/       private Python environments
  cache/              downloaded weights and runtime caches
  credentials/        private per-launch keys
  downloads/          acquisition records
  servers/            lifecycle logs and measurements
  connections/        generated endpoint connection files
```

On the existing DGX installation, `work/serving` was linked to the earlier physical
workspace at `spo_legal/small_lm/inference/work/` on 28 October. The link and file
identities were checked: it reuses the same environment and cache. Do not delete that
backing directory while the link refers to it. No environment/weight files were moved
or reinstalled, and historical records retain their original paths. Fresh machines
create an ordinary `work/serving/` directory. `--workspace` selects another location.

The DGX inspection found complete weight files and required config/tokenizer files for
all four selected checkpoints, with matching pinned revisions. This is cache presence/
size evidence, not a checksum audit or runtime verification of Gemma/SEA-LION. Qwen
serving uses its cached local snapshot in Hub offline mode; those weights need no
redownload. The interpreter path below assumes the earlier environment already exists.

```bash
ENGINE_PYTHON="$PWD/work/serving/environments/vllm032/bin/python"
SERVER_RUN="$PWD/work/serving/servers/qwen-integrated-001"
```

For a new machine/environment, explicitly run `python3 -m spo_legal.serving install`.
Reuse an existing successful installation. Acquire the profile's checkpoint with
`"$ENGINE_PYTHON" -m spo_legal.serving download`. The additional-model queue is now
`"$ENGINE_PYTHON" -m spo_legal.serving.download_models`; it keeps the previous cache,
queue records and download behavior, using `configs/serving/checkpoints.json`.

Inside tmux, launch the model using a fresh server-record directory. The script is a
thin entry point to `serving/`; it uses the Python you select and never installs an
environment or downloads weights automatically:

```bash
"$ENGINE_PYTHON" scripts/start_model.py \
  --config configs/serving/qwen35_4b_bf16.json \
  --run-dir "$SERVER_RUN" \
  --connection-output "$PWD/work/serving/connections/qwen-integrated-001.json"
```

Wait for `ready | model ... | connection ...`, then detach with Ctrl-b followed by d.
The connection file is published automatically after the model passes readiness. If
`--connection-output` is omitted, it is saved as `connection.json` inside this launch's
record directory. The module form `python -m spo_legal.serving serve` accepts the same
options (`--profile` and `--config` are aliases).

The server stays in the foreground under tmux. A translation batch finishing does
not stop it. If readiness or connection export fails, startup is recorded as failed
and the supervisor shuts down its own engine. Existing connection files are refused
before GPU loading and are never overwritten, including a concurrent export race.
Use a fresh run/connection name for another launch; saved connection files remain as
evidence after shutdown and do not prove an endpoint is still alive.

The explicit exporter remains available if you need another fresh connection file
for an already ready launch:

```bash
"$ENGINE_PYTHON" -m spo_legal.serving connection \
  --run-dir "$SERVER_RUN" \
  --output "$PWD/work/serving/connections/qwen-integrated-001-copy.json"
```

Export verifies the owned live supervisor/engine and matching recorded profile. It
copies the credential file reference, never the key. The resulting adapter uses HTTP
without requiring those PID files, `/metrics`, or server control. Declared vLLM
tokenization is used to reject prompt-plus-output overflow without truncating input.
Other endpoints can declare tokenization unavailable; the run records that limitation.

`configs/connections/qwen35_4b.example.json` illustrates manual connection setup using
`SPO_CHAT_API_KEY` from the environment or an explicitly supplied `--env-file`.
For a remote/tunneled endpoint, set its reachable base URL and a credential reference
readable by the experiment process. Keep HTTPS for remote hosts, or use a loopback
SSH tunnel. The adapter does not open tunnels or discover remote credentials.
Capabilities/model identity in a manual connection are declarations, not remote
attestation; configure them accurately. Endpoint redirects and inherited proxies are
disabled, and unknown configuration fields or unsupported controls are rejected.

## Configure concurrency in one engine

Choose `configs/serving/qwen35_4b_bf16_concurrent.json` in the start command to try
two sequences. It reuses exactly the same pinned BF16 checkpoint/cache as the
single-sequence profile, uses the same port, and is an alternative launch rather
than a second simultaneous engine. The single-sequence Qwen 4B capacity is unchanged.

| Serving field | Meaning |
| --- | --- |
| `server.max_num_seqs` | Sequence scheduling capacity; configurable from 1 to 1024. This validation range is not a hardware capacity recommendation. |
| `server.kv_cache_memory_bytes` | Explicit cache allocation. The concurrent example increases 2 GiB to 4 GiB; this is not a total process memory cap. |
| `server.max_model_len` | Per-request context capacity, including prompt and generated tokens; remains 32,768. |
| `server.max_num_batched_tokens` | Token budget per engine iteration; remains 1,024 with chunked prefill. It must be at least `max_num_seqs`. |
| `monitoring.*` | Available RAM/disk thresholds and sampling policy, independently of request scheduling. |

Changing serving capacity requires a server restart. It never silently lowers
context, output allowances or precision. Increasing sequence capacity does not
guarantee that two maximum-length requests fit together or that throughput improves;
cache pressure can cause waiting or preemption. With an explicit KV allocation,
`gpu_memory_utilization` does not size the cache. See the pinned
[vLLM engine arguments](https://docs.vllm.ai/en/v0.32.0/configuration/engine_args/).
The shared-host guard still provides best-effort protection, not memory reservation.

The experiment owns its separate `execution.concurrency` limit. Increasing only
`max_num_seqs` cannot make a sequential batch submit more work. Independent cases can
advance together; each staged case must preserve references -> decomposition -> graph
order. The serving component does not schedule cases or modify pipeline dependencies.
Concurrent requests use one shared adapter with initialization locked only while
loading credentials. HTTP handlers, streams and partial-output state are local to
each call; the caller must provide distinct stage artifact directories.

First compare one engine at concurrency 1 and 2 with the same workload and generation
settings. Record total batch time, per-request latency, throughput, memory, queueing,
preemption and failures. The example profile has static verification only, not a
performance or maximum-context result. The dual-model setup above uses separate
ports and per-port lifetime locks, with serialized startup and shared RAM guards.

## Handoff to the experiment runner

Select the generated connection in the experiment's existing `model` block:

```json
{
  "provider": "chat_endpoint",
  "connection_config": "work/serving/connections/qwen-integrated-001.json",
  "generation_config": "configs/generation/qwen35_non_thinking.json"
}
```

These fields extend the experiment's normal model settings, including temperature,
output allowance and request deadline. No Qwen-specific translation code or model
registry is needed. Selecting another compatible running model means selecting its
connection; changing a name does not reload the server's checkpoint. Connection
authentication references must be readable on the experiment host; for a different
host, explicitly adapt the address and credential reference as described above.

The overall execution layer owns readiness/model checks before dispatch, bounded
case concurrency, failure/interrupt dispatch policy, aggregate progress and batch ETA.
It must never automatically start/stop this server. The subsequent execution increment
now supports bounded case concurrency for `chat_endpoint` (1 to 64; default 1).
Gemini remains at 1. `configs/experiments/slm-default/qwen35_4b/pilots/qwen_two_case_concurrent.json` selects the
Wonosari/Bale Bandung two-case manifest and the `qwen-concurrent-001` connection with
concurrency 2. It uses direct few-shot translation, non-thinking, no correction and
no reconstruction, with a 16,384-token output ceiling. This configuration has not
been run through the refactored concurrent runner.

Ctrl-C in a concurrent experiment requests a drain: it stops new case dispatch and
waits for complete active case workflows, potentially until their request deadlines.
Further Ctrl-C presses also request draining; threads are not forcibly killed. The
summary stays `draining` until active cases finish and is then `interrupted`. An
uncertain request or stop-on-failure also halts dispatch and drains active cases.
SIGTERM/machine failure can interrupt the process abruptly; retained case artifacts
and active/not-run membership help inspection but automatic recovery is not provided.
The recorded elapsed time covers the whole batch, not the sum of overlapping cases.

## Use the ordinary translation runner

Set `PACKET` to a prepared packet path, then run the direct procedure:

```bash
"$ENGINE_PYTHON" -m spo_legal translate \
  --provider chat_endpoint \
  --connection-config work/serving/connections/qwen-integrated-001.json \
  --generation-config configs/generation/qwen35_thinking.json \
  --packet "$PACKET" \
  --translation-system direct --prompt-style few-shot \
  --temperature 1.0 --max-output-tokens 16384 --request-timeout 7200 \
  --no-correction --output-dir runs/development/qwen-integration
```

This command is an example for an explicitly requested live run. It is not run by
installation, serving, connection export or source checks. The generation ceiling and
deadline are example experimental choices, not established optimal settings. Context
defaults remain 32,768 tokens; increasing output does not automatically increase cache
capacity. Staged calls with a larger prompt/output budget may need a revised serving
profile before they fit. Non-thinking's general-task sampling also requires explicitly
selecting `--temperature 0.7`; temperature remains a normal run flag.

The batch entry point accepts the same connection/generation settings:

```bash
"$ENGINE_PYTHON" -m spo_legal.execution.runners.batch \
  --provider chat_endpoint \
  --connection-config work/serving/connections/qwen-integrated-001.json \
  --generation-config configs/generation/qwen35_thinking.json \
  --manifest "$MANIFEST" --translation-only --no-correction --stop-on-failure \
  --max-output-tokens 16384 --request-timeout 7200 \
  --output-dir runs/development/qwen-integration-batch
```

Direct/staged procedures, SR validation and eligible repair/reconstruction stay owned
by the shared pipeline. Schema mode sends the procedure's response schema as
`response_format.json_schema`; JSON mode sends `json_object`. Backend rejection is
retained as a failure, with no silent downgrade to unconstrained generation. vLLM's
[structured-output](https://docs.vllm.ai/en/v0.32.0/features/structured_outputs/)
and [reasoning](https://docs.vllm.ai/en/v0.32.0/features/reasoning_outputs/)
documentation describe these controls; support with our complete schemas still needs
live verification.

## Read records and stop the server

Shared stage directories retain `system.txt`, `user.txt`, exact credential-free
`request.json`, `metadata.json` and `response.txt`. Returned reasoning is saved to
`reasoning.txt`. For endpoint calls, `transport/` additionally contains original
`response.sse`, flushed content/reasoning partials, and atomic `progress.json`.
Generation errors retain partial output. A length limit is an explicit failed stage;
dependent translation stages or reconstruction never consume it as a completed SR.
No automatic request retries are made. Rerunning a case creates a new run and does
not resume an unfinished token/KV state. Shared experiment resume remains separate
framework work; the earlier standalone runner is archived, not an active alternative.
If a submitted stream fails without a confirmed finish, the adapter records its
request state as uncertain and the batch stops before submitting another case, even
when ordinary case failures would continue. Check backend request state or stop/restart
the owned server before an explicit retry. Interrupts preserve case/batch status and
remaining unstarted membership; shared JSON records are replaced atomically.

The overall request deadline is checked between reads. A blocked read is bounded by
the configured socket/idle timeout, so it may outlast the overall deadline by up to
that read timeout. Usage keeps missing counters null. `/metrics` is used for owned
server monitoring, not required for ordinary endpoint generation. Structural success
and normal stream completion remain distinct from semantic faithfulness.

`status --watch` also displays recorded sequence/context/cache capacity, the published
connection path, heartbeat age, running/waiting requests, KV-cache usage in percent,
sampled output tokens/s, preemption count and device-wide GPU utilization. Metrics
describe all clients of this engine, not only one experiment. Missing values stay
null; stale heartbeats and process-liveness flags must be considered alongside a
recorded `ready` status. Queue delays count toward request timeouts, so configure the
experiment deadline and connection idle timeout for the intended workload. Native
[vLLM metrics](https://docs.vllm.ai/en/v0.32.0/usage/metrics/) and complete samples remain
in `resources.jsonl`; the startup log remains `engine.log`. A serving endpoint cannot
estimate a whole experiment's ETA because it does not own its case list.

The configured experiment launcher provides the separate live batch/per-case view
and historical ETA. See [experiment progress and watch mode](../../docs/CODEBASE.md#live-experiment-progress-and-eta).
It reads saved execution records and never starts or stops this serving process.

```bash
"$ENGINE_PYTHON" -m spo_legal.serving status --run-dir "$SERVER_RUN" --watch
"$ENGINE_PYTHON" -m spo_legal.serving stop --run-dir "$SERVER_RUN"
```

Ctrl-c stops the monitor. The explicit stop command retains the existing identity and
owned-process checks. Resource guards remain best-effort monitoring on a shared host,
not a reservation or hard memory cap. The old `small_lm` commands and package are
retired. Their source is preserved under
[`deprecated/small_lm/`](../../deprecated/small_lm/ARCHIVE.md); current experiments use
the shared route above. Serving's owned-endpoint client contains readiness/metrics
only. Model generation has one transport implementation in the chat-endpoint adapter.
