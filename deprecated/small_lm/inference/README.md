# Qwen inference engine

**28 October integration:** active server/acquisition implementation now lives in
[`serving/`](../../serving/README.md), and `chat_endpoint` connects it to the normal
translation runner. This folder retains compatibility imports and the standalone
diagnostic runner. Use the serving guide for the new route. The workspace stays here
to preserve existing environments, caches and pilot records.

Run the original Qwen3.5-4B checkpoint through a private vLLM endpoint on a Linux
NVIDIA machine. This folder owns deployment and recorded inference requests. The
existing `translation/direct/`, future staged system, prompts, SR validation,
correction and reconstruction remain outside this engine.

**Historical status:** installation and the later Qwen 4B five-case generation succeeded
on Spark on 26 October. Two outputs hit the generation limit; the three normal-stop
outputs failed SR validation during later inspection. Those pilot records do not
verify the new endpoint adapter or refactored serving path. No tests were run.

## How it connects

```text
direct / staged translation
          -> models/ runtime + chat-endpoint adapter
          -> authenticated HTTP endpoint
          -> this supervisor -> vLLM -> original Qwen weights
```

The main pipeline now offers `chat_endpoint` alongside Gemini/fixture. The adapter
uses an explicit connection file; the diagnostic `infer` command below still consumes
prepared messages and local supervision records. It remains separate from formal
pipeline execution and does not invoke SR validation, correction or reconstruction.

The generated `response.txt` contains final content only. Reasoning is saved
separately. Neither completion nor JSON-looking output establishes SR validity or
meaning preservation; those checks belong to the research pipeline.

## Files and initial settings

| File | Responsibility |
| --- | --- |
| `profiles/qwen35_4b.json` | Pinned checkpoint, BF16 deployment, explicit generation modes and resource reserves |
| `config.py` | Validate settings, build server arguments and effective chat requests |
| `environment.py` | Explicit installation into a new private virtual environment |
| `download.py` | Fetch the pinned checkpoint without loading a GPU model; retain progress and completion state |
| `server.py` | Preflight, supervise one owned process group, monitor and stop it |
| `resources.py` | System RAM/swap, disk, device-wide GPU and owned-group RSS measurements |
| `client.py` | Authenticated tokenization and one-attempt streaming inference |
| `runner.py` | Ordered prepared requests, per-attempt records, progress, ETA and resume |
| `records.py` | Atomic status, locks, process identity and safe diagnostic categories |
| `__main__.py` | `plan`, `install`, `download`, `serve`, `infer`, `status`, `stop` |
| `work/` | Ignored private environments, caches, credentials and execution records |

The profile pins `Qwen/Qwen3.5-4B` revision
`851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, native BF16, and vLLM **0.32.0**.
It uses text input only, one concurrent sequence, 32,768 context tokens, a 2 GiB
KV-cache allocation, 1,024-token prefill batches, eager execution, and no prefix
caching. The cache allocation is **not a cap on total model/process memory**.
Runtime buffers and hybrid recurrent state require additional space.

The profile also sets `gpu_memory_utilization` to 0.20. In vLLM 0.32 this still
affects the startup free-memory admission check, even with an explicit KV size.
The explicit KV size overrides fraction-based cache sizing; neither setting is
a hard operating-system memory cap. This avoids the default near-whole-device
startup budget on the shared Spark. `cuda_home` points to its already installed
CUDA 13 toolkit and selects that toolkit's `ptxas` for Triton. Change that path
or set it to null in a profile for another host.

Thinking is explicitly **on**, matching Qwen's released default behavior. The
profile contains separate publisher-recommended general-task sampling settings:
thinking uses temperature 1.0/top-p 0.95; non-thinking uses 0.7/0.8. Both use top-k
20, presence penalty 1.5, repetition penalty 1.0 and min-p 0. These are starting
conditions, not validated legal-translation settings. Seed 42 and an 8,192-token
generation ceiling are explicit experimental choices. Thinking consumes that same
generation allowance, so a truncated response may contain reasoning without final SR.

Change settings in a separate profile when establishing another condition. The
deployment is intentionally modest; it is not a fastest-configuration claim.

## Deploy a versioned checkout

The deployment has three separate parts: Git supplies the recorded source version,
a private Python environment supplies vLLM/PyTorch, and `serve` loads the checkpoint
and keeps the model available for requests. Cloning the code does not install its
dependencies or download Qwen's weights. The commands below use ordinary shells;
the project has no dependency on a command wrapper.

### Publish the source and connect

Run this from the local repository in Windows PowerShell after reviewing and
committing the intended changes:

```powershell
git push origin main
```

`origin` is the configured remote repository and `main` is the branch to publish.
Push uploads commits on that branch; it does not include uncommitted working-tree
edits. A local commit must be pushed before a clone from GitHub can contain it.
Committing the engine does not itself perform this publication step.

Connect to the target machine, replacing the account and host:

```powershell
ssh USER@DGX_HOST
```

This opens a shell running on the DGX. All subsequent Bash commands execute there.
The DGX account's SSH login and access to the GitHub repository are separate; a
private repository requires GitHub authentication available to that account.
Run Git as the logged-in SSH user without sudo. With normal per-user credential
configuration, any saved authentication belongs to that Linux account; it does not
log other Linux accounts into GitHub.

### Clone and record the source version

```bash
mkdir -p "$HOME/projects"
git clone --branch main https://github.com/lab-lexin/IndoLegalCaseNL-2-Symbolic.git "$HOME/projects/IndoLegalCaseNL-2-Symbolic"
cd "$HOME/projects/IndoLegalCaseNL-2-Symbolic"
git rev-parse HEAD
```

`mkdir -p` creates the parent directory if needed. `git clone` creates a fresh
checkout in `~/projects/IndoLegalCaseNL-2-Symbolic`; choose a new destination if that directory already
contains files. `cd` makes it the working directory so Python can find `spo_legal`.
`git rev-parse HEAD` prints the exact source commit; retain it with the experiment.
For a run tied to an earlier commit, use `git checkout --detach YOUR_COMMIT_SHA`
before installation/launch. This selects a fixed source version for the run.

For later updates, stop this checkout's server, review local changes, and use
`git pull --ff-only` on its branch. Fast-forward-only refuses divergent histories
instead of creating a merge. A detached checkout requires explicitly selecting the
next published commit. Do not change the checkout while its server or requests run.

### Keep installation and serving inside tmux

From the cloned project directory:

```bash
tmux new-session -s spo-qwen -c "$PWD"
```

This creates a persistent terminal session named `spo-qwen` in the project directory.
The commands below run inside it. Ctrl-b, then d detaches from the session without
stopping its program. After reconnecting through SSH, `tmux attach -t spo-qwen`
returns to the same terminal. tmux does not preserve a job through reboot or OOM.

Define paths in that tmux shell, then inspect the planned deployment:

```bash
ENGINE_WORKSPACE="$PWD/spo_legal/small_lm/inference/work"
ENGINE_PYTHON="$ENGINE_WORKSPACE/environments/vllm032/bin/python"
ENGINE_SERVER_RUN="$ENGINE_WORKSPACE/servers/qwen-first"
python3 -m spo_legal.small_lm.inference plan
```

The variables name this checkout's private work directory, future environment
interpreter, and a new server-record directory. Setting them creates no files.
`python3 -m` runs the named Python module from the checkout. `plan` prints the
effective configuration and launch command without importing vLLM, contacting an
endpoint, downloading weights or writing a run. Its interpreter path is the Python
used for inspection; the real launch below uses the installed environment.

### Install the private Python environment

Use the host's Python 3.11-3.14 to run the installer:

```bash
python3 -m spo_legal.small_lm.inference install
cat "$ENGINE_WORKSPACE/environments/vllm032/installation.json"
```

`install` creates `work/environments/vllm032/`, installs vLLM 0.32.0 and its required
PyTorch 2.13.0 using public PyPI/CUDA-13 indexes, and saves the pip report, log and
resolved package inventory. It installs into the new virtual environment without
changing system Python or drivers. The model weights are downloaded at server
launch, not during this dependency installation.

`cat` displays the installation record. Continue when its status is
`installed_not_runtime_verified`. Installation output is retained in
`work/environments/vllm032/installation.log`; inspect it if the installer fails.
Binary-only installation fails if a compatible wheel is unavailable instead of
silently compiling packages. A failure preserves the partial environment and
records; choose a new destination for a subsequent attempt. The initial environment
recipe succeeded on Spark with vLLM 0.32.0 and PyTorch 2.13.0+cu130. An existing
successful environment does not need reinstallation; `install` intentionally
refuses to overwrite its destination.

### Download the checkpoint before GPU startup

Still inside tmux, using the installed environment:

```bash
"$ENGINE_PYTHON" -m spo_legal.small_lm.inference download
```

This fetches the profile's exact repository/revision into `work/cache/weights/`.
It reuses complete cached files, leaves previous partial files intact, and lets the
Hub client manage further transfers. The command uses HTTP with Xet disabled and
two file workers for this recovery path. It hides CUDA devices and imports no model
runtime. No GPU model is allocated while downloading.

Transfer progress is visible in the terminal and retained in
`work/downloads/<attempt>/download.log`. The printed record directory also contains
`download.json`; continue when its status is `downloaded_not_runtime_verified`.
Completion checks the expected local shard files and their sizes, not cryptographic
integrity or model behavior. The first Qwen3.5-4B checkpoint is about 9.3 GB, so this
step can take longer than the GPU startup deadline on a slow connection.

This step shares a lock with `serve`, preventing this checkout's server and downloader
from starting together. There is no whole-download 20-minute timer; HTTP responses
have a 60-second timeout. Do not start another download while one is running.

### Cache the other comparison models

The separate `small_lm/download_models.py` command downloads original BF16
checkpoints before their serving integration is ready. Its pinned inventory is
`configs/serving/checkpoints.json`; this is a download manifest, not a vLLM serving profile.

| Queue ID | Repository | Weight files, approximately |
| --- | --- | --- |
| `qwen35-9b` | `Qwen/Qwen3.5-9B` | 19.31 GB |
| `sea-lion45-e2b` | `aisingapore/Gemma-SEA-LION-v4.5-E2B-IT` | 10.25 GB |
| `gemma4-e4b` | `google/gemma-4-E4B-it` | 15.99 GB |

The manifest records the exact repository commits, filenames, byte sizes and Hub
blob identifiers. It includes tokenizer/configuration files and skips illustration
images. The three downloads total about 45.6 GB with their supporting files. These
are disk sizes, not total runtime memory requirements.

From the project root, create a persistent download terminal:

```bash
tmux new-session -s spo-model-downloads -c "$PWD"
```

Inside that terminal, start the queue using the already installed private Python:

```bash
./spo_legal/small_lm/inference/work/environments/vllm032/bin/python -u -B \
  -m spo_legal.small_lm.download_models
```

It waits for any identity-verified, still-active earlier `inference download`
command owned by this user, including the existing Qwen 4B transfer. It then downloads
the three models in table order, one model at a time with at most two file workers.
The queue uses its own lock and the same `work/cache/weights/` cache; it does not
take `serve.lock`, load CUDA/model weights, or reserve the GPU. Once the earlier
download exits, serving the completed Qwen 4B and downloading another checkpoint
can overlap. Network and disk remain shared resources.

Before transfer, free disk must cover all missing inventory files plus a 30 GiB
reserve. The reserve is checked again between models; it is not a disk quota.
Existing partials are not subtracted from this conservative space estimate.

Progress prints every five seconds during transfer and is saved under
`work/downloads/model_queue/<run-id>/`. It counts complete weight files and partial
weight files currently open by this queue process, excluding remnants from older
attempts. Percentages describe observed weight bytes; buffered writes can make them
advance in steps. They do not measure configuration-file progress or checksum validity.

Each run retains `checkpoints.json`, atomic `queue.json` with heartbeat/model states,
and `download.log` with transfer progress and Hub warning/retry messages. Completion
requires every inventory file to exist with its recorded size. It does not establish
GPU compatibility, successful inference, or cryptographic checksum verification.

Ctrl-b then d detaches. Reattach with `tmux attach -t spo-model-downloads`.
From another terminal in the project root, inspect the latest queue:

```bash
./spo_legal/small_lm/inference/work/environments/vllm032/bin/python \
  -m spo_legal.small_lm.download_models --status
```

If a transfer fails, the queue stops with a recorded failure rather than silently
skipping a checkpoint. Rerun the same command to create a new record, reuse completed
cached files, and let the Hub client manage partial-file resumption. Previous records
are retained. HTTP transfers retain the Hub client's bounded reconnect/resume behavior;
there is no extra whole-queue retry loop. No packages need to be reinstalled.

The pinned repositories were public and ungated when this manifest was prepared.
Optional `HF_TOKEN` authentication is honored from the process environment and is
not copied into queue records. A login saved under the default Hugging Face home
is not automatically visible because this command uses the workspace's private
`cache/huggingface/` home.

To fetch only selected checkpoints, specify their queue IDs, for example
`--models sea-lion45-e2b gemma4-e4b`. The optional Gemma E2B parent is not included.
Qwen serving settings and Gemma/SEA-LION backend integration remain separate work.

### Load Qwen and start the endpoint

```bash
"$ENGINE_PYTHON" -m spo_legal.small_lm.inference serve --run-dir "$ENGINE_SERVER_RUN"
```

This uses the private environment's Python to start our supervisor, which starts
vLLM. `--run-dir` selects a fresh directory for this launch's records. Do not reuse
a previous launch directory; choose another name for the next launch.

`serve` checks the cached checkpoint and resources, loads the model from the pinned
local snapshot, and waits for the expected endpoint/model to respond. Missing files
fail early with `model_cache_incomplete_run_download_first`. Hub offline mode keeps
checkpoint fetching outside GPU startup. The private environment's bin directory
and configured CUDA bin directory are added to the child PATH so installed tools
such as `ninja` are discoverable.

The server remains in the foreground and writes `engine.log` during startup. Wait
for `ready` before sending requests. GPU startup has a 1,200-second deadline; there
is no invented loading percentage or ETA. Detach from tmux with Ctrl-b, then d to
leave it running. A deadline failure does not by itself establish an out-of-memory
error; inspect the saved engine log and download state before retrying.

The endpoint binds **127.0.0.1:8010**. An occupied port causes an explicit failure.
Each launch generates an API key stored only in a mode-0600 file under
`work/credentials/`; its value never appears in a command line, run JSON or request
artifact. Keep that directory private. The server receives the key through
`VLLM_API_KEY`. Credentials are separate from retained server/request records.

### Monitor or stop the owned server

In another SSH terminal, enter the same checkout and define its paths again; shell
variables from the tmux session are not automatically available in this terminal:

```bash
cd "$HOME/projects/IndoLegalCaseNL-2-Symbolic"
ENGINE_WORKSPACE="$PWD/spo_legal/small_lm/inference/work"
ENGINE_PYTHON="$ENGINE_WORKSPACE/environments/vllm032/bin/python"
ENGINE_SERVER_RUN="$ENGINE_WORKSPACE/servers/qwen-first"
"$ENGINE_PYTHON" -m spo_legal.small_lm.inference status --run-dir "$ENGINE_SERVER_RUN" --watch
```

`status` reads the saved heartbeat/resource measurements and checks whether the
recorded processes are alive. `--watch` refreshes the display every five seconds.
Ctrl-c stops this monitor and leaves the server running. To stop the server:

```bash
"$ENGINE_PYTHON" -m spo_legal.small_lm.inference stop --run-dir "$ENGINE_SERVER_RUN"
```

`stop` verifies the supervisor's user, host, boot ID and process birth time. It
signals that supervisor, which terminates its own newly created engine process
group. It never kills processes by name, all user processes, containers or unrelated
tmux sessions. Status displays the saved heartbeat and whether the supervisor is alive.
If the supervisor was killed, `stop` can instead signal its still-live recorded
engine after the same identity checks. It does not search for replacement processes.

## Supply prepared model requests

For the existing development cases, export the messages from the main direct
translator rather than writing another prompt:

```bash
python3 -m spo_legal.small_lm.prepare_requests --limit 5 --prompt-style few-shot --output-dir "$ENGINE_WORKSPACE/inputs/development-five-few-shot"
```

This bridge uses `translator_input()` and `translation.direct.prompts.compile_translator()`
from the main codebase. It takes the first five entries of
`deprecated/data/selection_manifest_substantive.json`, in order: Bondowoso, Wonosari, Sukoharjo,
Bale Bandung and Sidoarjo. It verifies their source slices and exports the current
instructions, the same two synthetic demonstrations, and each selected case input.
It makes no model calls. Use `--prompt-style zero-shot` with a new output directory
for a separate condition without demonstrations.

The output contains `prepared_requests.json`, a frozen selection manifest, packet
verification, per-case readable prompts, and `preparation.json` with prompt/source
hashes. Generation settings come from the inference profile. Pass the generated
JSON path to `infer --requests`. This exports initial translation calls only;
shared pipeline validation, correction and reconstruction are not invoked by the
standalone inference runner. A completed generation is not a validated SR.

An export from the current compiler is not necessarily identical to a historical
Gemini run: compare the saved prompt versions/hashes before claiming a matched
model comparison. In particular, the current direct prompt is v0.9, while the
retained 2026-10-25 five-case Gemini run used v0.8.

For other already-prepared stages, the accepted request format is below.

Create a UTF-8 JSON file with this shape, using the real stage instructions and
input produced by the translation system:

```json
{
  "requests": [
    {
      "id": "case_a_translation",
      "case_id": "case_a",
      "stage": "translation",
      "messages": [
        {"role": "system", "content": "The selected translation instructions"},
        {"role": "user", "content": "The exact selected translation input"}
      ],
      "generation": {"thinking": false}
    }
  ]
}
```

`generation` is optional. Its explicit overrides take priority over profile
settings. Switching thinking selects the corresponding sampling profile; further
sampling overrides remain explicit. Every final request body is saved exactly as
sent. There is no automatic prompt, demonstration, schema enforcement, repair or
verbalization added here.

From the project root with the setup variables defined:

```bash
ENGINE_REQUEST_RUN="$ENGINE_WORKSPACE/requests/first_qwen"
"$ENGINE_PYTHON" -m spo_legal.small_lm.inference infer --server-run "$ENGINE_SERVER_RUN" --requests prepared_requests.json --run-dir "$ENGINE_REQUEST_RUN"
```

`infer` reads the prepared messages, uses `--server-run` to discover the authenticated
endpoint, and saves request/response records under `--run-dir`. This is the command
that submits generation work; starting the server alone does not translate cases.
Run a longer request queue inside tmux too so the client survives SSH disconnection.

All prompts are tokenized by the same server/template before generation. A prompt
plus output allowance exceeding the configured context stops the batch without
truncation. Each request has one HTTP attempt; interrupted transport stops the queue.
The 1,800-second overall deadline is checked between reads; a blocked read is bounded
by the 180-second socket timeout. These are separate from the main Gemini adapter's
120-second policy, which is unchanged.

Inspect live progress with
`"$ENGINE_PYTHON" -m spo_legal.small_lm.inference status --run-dir "$ENGINE_REQUEST_RUN" --watch`.
After interruption:

```bash
"$ENGINE_PYTHON" -m spo_legal.small_lm.inference infer --server-run "$ENGINE_SERVER_RUN" --requests prepared_requests.json --run-dir "$ENGINE_REQUEST_RUN" --resume --retry-incomplete
```

Resume requires the exact same inputs/profile and skips completed generations.
Retrying failed, interrupted or length-limited requests requires
`--retry-incomplete`, preserving the old attempt in its own directory. The runner
requires a confirmed idle engine before submitting work. If cancellation/idle state
cannot be confirmed, stop that owned server and start a fresh one with the same
profile before retrying. A new server's identity is recorded. There is no automatic
retry after an uncertain timeout and no continuation from a partial token/KV state.

## Monitoring and retained records

Server records contain the profile, launch command, package/environment allowlist,
readiness/failure state, process identities, engine log and timestamped resource
samples. Monitoring runs every five seconds. Initial admission requires at least
32 GiB system-available memory and 30 GiB free disk. Three consecutive samples below
the running reserve of 16 GiB trigger shutdown of our engine. These are configurable
starting reserves, not guaranteed isolation or proof that a workload fits. A polling
guard can miss sudden allocation spikes. CPU thread settings do not reserve GPU time.

Request batches contain:

```text
inputs.json, profile.json, batch.json
requests/<request-id>/
    tokenization.json
    attempt_001/
        request.json             exact credential-free HTTP body
        response.sse             original streamed response bytes
        response.partial.txt     final-content fragments flushed during generation
        reasoning.partial.txt    separately flushed reasoning fragments
        response.json            assembled response and native usage
        response.txt             final content, without reasoning
        reasoning.txt            generated reasoning, when returned
```

Complete streams are fsynced; status JSON is atomically replaced after flushing.
Partial files remain available after failure. Progress distinguishes completed and
incomplete generation, never claiming semantic correctness. Usage normalization
retains unknown counters as null. No W&B account, upload or telemetry dependency is
introduced; these records provide an eventual dashboard integration point.

ETA becomes available after at least two completed requests with the same stage
and generation settings. It uses recent requests with nearby input lengths. Its
range is a heuristic from observed durations, not a statistical confidence interval.
Unknown output lengths, conditional future stages and competing GPU jobs can change
the estimate. Progress tracks elapsed time, first output, stream activity and
separate content/reasoning character counts; it does not pretend streaming chunks
are tokens or maximum output tokens are percent complete.

GPU utilization is device-wide, including other users. Process-group RSS is a sum
that can count shared pages more than once and does not fully attribute CUDA memory.
Do not add these figures together. Unsupported measurements remain null.

## References

- Qwen Team (2026). [Qwen3.5-4B model card](https://huggingface.co/Qwen/Qwen3.5-4B),
  including non-thinking configuration and recommended sampling settings.
- vLLM Project (2026). [v0.32.0 release](https://github.com/vllm-project/vllm/releases/tag/v0.32.0):
  CUDA 13 release wheels for ARM64/x86-64 and PyTorch requirements.
- vLLM Project. [Versioned engine arguments](https://docs.vllm.ai/en/v0.32.0/configuration/engine_args/),
  [reasoning outputs](https://docs.vllm.ai/en/v0.32.0/features/reasoning_outputs/),
  [tokenization protocol](https://github.com/vllm-project/vllm/blob/v0.32.0/vllm/entrypoints/serve/tokenize/protocol.py).
- NVIDIA. [Serving configuration on DGX Spark](https://build.nvidia.com/spark/vllm/advanced).
- Hugging Face. [Download files from the Hub](https://huggingface.co/docs/huggingface_hub/guides/download)
  and [Hub environment variables](https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables),
  including pinned snapshots, private cache paths and HTTP/Xet transport selection.
