# Kaggle pilot: Qwen 3.5 4B translates judicial text to SPO

This experiment asks how an existing small instruction-tuned model handles our current
Indonesian judicial-text translation task before our task-specific fine-tuning. Start
with one complete prepared case, then run **the same model on all five cases**. Model
comparison and fine-tuning come after inspecting these results.

Status: the first live Kaggle pilot completed on **2026-10-21**, kernel version 2.
All six generations completed without truncation; none passed strict structural validation.
Three five-case responses used Markdown fences; Sidoarjo and Sukoharjo contained
undeclared references. The separate Sidoarjo setup response repeated the same reference
error. No corrections or verbalization were performed. Meaning remains unevaluated as a
benchmark; a brief source review also found meaning problems in Sidoarjo.

The five-case phase took 521.6 seconds, with 30.0–35.4 decoded tokens/s and a maximum
sampled device usage of 5,669 MiB on GPU 0; GPU 1 remained unused. The initial CUDA
engine build took 1,983.1 seconds, separate from generation. These are development
observations for this exact quantized condition, not native-BF16 or accuracy claims.

## The experiment in one view

```text
Existing exact source packets + current translator instructions/demonstrations
    -> Qwen 3.5 4B, Q8_0, executed by llama.cpp on Kaggle T4
    -> original response + existing Python structural validator
    -> source-to-SPO review and measured generation time / memory
```

The default `first-then-five` stage performs **six generations** in one model session:

1. Sidoarjo's complete substantive packet is the short setup case.
2. If it returns a complete, nonempty response, run Bondowoso, Wonosari, Sukoharjo,
   Bale Bandung, and Sidoarjo. The last is a fresh generation, not a reused answer.

Invalid JSON or references in a complete response are retained and do not prevent the
five-case phase. An incomplete setup response stops before that phase. A server/transport
failure stops the job because the previous generation may still be running. There are
no automatic retries, reference corrections, verbalization calls, or model fallbacks.

## What is reused and what is new

The current helper imports `translation/direct/prompts.py`, `packets.py`,
`representation/schema.py` and `execution/layout.py`. Its allowlisted bundle includes
the representation and execution package initializers and the required modules.
The retained pilot used translator v0.7 and schema v0.2; new preparations use the active
translator compiler and record its metadata. Few-shot input contains only the two
packaged fictional demonstrations, then the selected passage/context IDs and text.
Corrected case representations and review notes never enter the bundle or model input.

The snapshot includes the selected packets and their normalized XML sources so exact
slices and hashes can be checked on Kaggle. Original judgment PDFs remain unverified.

All new scripts, settings, documentation, local tools, bundles, and downloaded results
belong under this folder. This intentionally leaves the existing Gemini pipeline and
project-level run directories unchanged. Commands below start at the project root.

| File | Responsibility |
| --- | --- |
| `settings.json` | One pinned model, engine, numerical profile, generation settings and input selection |
| `prepare_bundle.py` | Verify input selections and prepare an allowlisted private upload snapshot; no upload or inference |
| `kernel-metadata.json` | Private Kaggle script, internet enabled, T4 accelerator, attached input dataset |
| `bootstrap.py` | Kaggle entry script; verify/unpack the snapshot and call the runner |
| `engine.py` | Download/check the GGUF, build a pinned CUDA engine and manage its local server |
| `run.py` | Compile prompts, execute first/five phases, validate and retain results |
| `requirements-local.txt` | Pinned local Kaggle CLI; not inference dependencies |
| `retrieve_outputs.py` | Retrieve the specified latest kernel version into shorter local paths, with a hash receipt |
| `work/` | Ignored local preparations, optional caches, credentials, and downloaded results |

## Numerical profile and efficiency

The exact file is `Qwen3.5-4B-Q8_0.gguf` from `unsloth/Qwen3.5-4B-GGUF`, revision
`e87f176479d0855a907a41277aca2f8ee7a09523`. It is 4,482,403,488 bytes. The SHA-256 in
`settings.json` must match before loading. Q8_0 quantizes model weights; it does not mean
all calculations or tensors are 8-bit. This is a quantized deployment baseline.

T4 has no native BF16 tensor-core support. We use the engine's model implementation
rather than cast the entire model to FP16 or FP32 ourselves. Attention KV-cache types
are explicitly `f16`; internal computation and recurrent-state datatypes are managed
by llama.cpp. Its model/tensor details remain visible in the saved server log. This
configuration completed the retained T4 pilot. That establishes execution for this
condition, not semantic faithfulness or numerical stability across other conditions.

The initial profile uses GPU 0, one server slot, a 32,768-token context, an 8,192-token
output budget, small prompt microbatches, and flash attention off. These are initial
compatibility settings, not a fastest-settings claim. The other T4 is not automatically
used. There is no inference-time vision/audio processing or multimodal projector.

Each request uses the GGUF's embedded chat template with thinking disabled. The runner
saves the rendered text and exact token IDs, checks that prompt plus output budget fits,
and submits those IDs without automatic context shifting or memory-fit argument changes.
It stops rather than silently shorten the prompt. JSON is requested through the existing instructions; grammar/schema
constrained decoding is off. Prefix caching is off so cases are measured consistently.

Sampling starts at temperature 0.7, top-p 0.8, top-k 20, min-p 0, repeat penalty 1 and
seed 42. A seed does not guarantee identical results across engines or hardware. Any
settings change needs a new prepared snapshot and a separate run.

## Prepare locally

Python 3.11+ is needed for the pinned local Kaggle CLI. The inference runner itself uses
Python's standard library. Create an isolated CLI environment inside this folder:

```powershell
rtk proxy python -m venv spo_legal/small_lm/kaggle/.venv
rtk proxy spo_legal/small_lm/kaggle/.venv/Scripts/python.exe -m pip install -r spo_legal/small_lm/kaggle/requirements-local.txt
```

Authenticate using your own account; never paste a token into these settings or a prompt.
Kaggle CLI supports browser-based login:

```powershell
rtk proxy spo_legal/small_lm/kaggle/.venv/Scripts/kaggle.exe auth login
```

Alternatively use `KAGGLE_API_TOKEN` in the local process or the official token-file
mechanism described by Kaggle. Those credentials are used by the local CLI only. The
remote model is public and requires no API token. Account GPU access, remaining quota,
and available accelerators must be checked in the Kaggle UI before submission.

Prepare the default first-case-then-five job:

```powershell
rtk proxy python -B -X utf8 spo_legal/small_lm/kaggle/prepare_bundle.py --owner nano1410
```

The command prints a new directory inside `work/prepared/`. It contains:

```text
<preparation-id>/
    dataset/                  private upload contents
        spo-small-lm-bundle.zip
        spo-small-lm-bundle.sha256
        dataset-metadata.json
    kernel/                   submitted script and metadata
        bootstrap.py
        kernel-metadata.json
    bundle-manifest.json      exact file hashes and compiled-prompt metadata
    packet_validation.json    source/slice checks
    preparation.json          no-upload/no-model-call preparation record
```

Only named implementation files, current fictional prompt demonstrations, the selection
manifest, five packets and their XML sources are packaged. Credentials, corrected case
answers, old runs, virtual environments, engine caches and model weights are excluded.
Nothing is uploaded by preparation. Keep the printed ID; do not silently reuse a snapshot
after editing prompts or configuration. `--stage first` and `--stage five` are explicit
alternatives; the default covers the agreed sequence without a second model cold start.

## Submit and retrieve

In the commands below, replace `PREPARATION_ID` with the printed directory name. These
commands create/update external private resources and launch GPU work; preparation alone
does not execute them. The `rtk` prefix is for the local terminal. The remote Python
launcher starts subprocesses directly and does not require RTK on Kaggle.

For the first upload, create the private input dataset (do not add `--public`):

```powershell
rtk proxy spo_legal/small_lm/kaggle/.venv/Scripts/kaggle.exe datasets create -p "spo_legal\small_lm\kaggle\work\prepared\PREPARATION_ID\dataset"
```

For subsequent snapshots of that same dataset:

```powershell
rtk proxy spo_legal/small_lm/kaggle/.venv/Scripts/kaggle.exe datasets version -p "spo_legal\small_lm\kaggle\work\prepared\PREPARATION_ID\dataset" -m "Qwen 4B pilot snapshot"
```

Wait for dataset processing to finish before submitting. Keep the input dataset version
in your research notes; the downloaded run's bundle manifest identifies the exact code
and inputs used even if a newer dataset version is uploaded later.

```powershell
rtk proxy spo_legal/small_lm/kaggle/.venv/Scripts/kaggle.exe kernels push -p "spo_legal\small_lm\kaggle\work\prepared\PREPARATION_ID\kernel" --accelerator NvidiaTeslaT4
rtk proxy spo_legal/small_lm/kaggle/.venv/Scripts/kaggle.exe kernels status nano1410/spo-qwen35-4b-pilot
rtk proxy spo_legal/small_lm/kaggle/.venv/Scripts/kaggle.exe kernels logs nano1410/spo-qwen35-4b-pilot --follow
rtk proxy spo_legal/small_lm/kaggle/.venv/Scripts/python.exe -B -X utf8 spo_legal/small_lm/kaggle/retrieve_outputs.py --version KERNEL_VERSION
```

Replace `KERNEL_VERSION` with the submitted integer, such as `2`. The retrieval helper
checks that this is still the latest version before and after downloading; it stops
if another version has replaced it. It removes the repeated remote folder/run prefix
from local paths to avoid Windows path-length errors. Files remain byte-for-byte
unchanged, and `retrieval.json` records their original paths and downloaded hashes.
The local root is `work/downloads/version-<number>/`, with `summary.json`, `engine/`,
`first/`, and `five/` directly inside it. It does not launch inference.

Run the status/download commands again when needed; there is no background submission
loop. Do not submit the same generation again just because a local client disconnected.
The Kaggle web UI also exposes execution logs and output files.

The GPU job needs internet, a supported CUDA toolkit, CMake and a C++ compiler. It builds
the pinned llama.cpp source for SM75; it neither installs nor changes NVIDIA drivers.
For container images lacking an unversioned driver-library link, it locates the loaded
`libcuda.so.1` and explicitly supplies that existing library to CMake. Kernel version 1
failed at driver-library discovery before inference; version 2 resolved that setup issue.
Weights, engine builds and extracted code use `/tmp/spo_legal/small_lm/kaggle/work/`.
Retained outputs use `/kaggle/working/spo_legal/small_lm/kaggle/work/`. This avoids saving
several gigabytes of temporary model/build files as notebook outputs. Both map to this
experiment's folder structure. Temporary caches may need downloading/building again
in a new Kaggle session.

## Read a result

Begin with `work/runs/<run-id>/summary.json`. It distinguishes setup/build/download time,
model startup, the first case, and the five-case phase. A complete setup response is a
mechanical gate, not a semantic-quality judgment. A technically completed job can still
contain invalid representations; all case statuses and denominators remain visible.
After local retrieval, the same file is `work/downloads/version-<number>/summary.json`.
The runner exits nonzero when responses fail validation, so Kaggle may display `ERROR`
even when all requested generations ran. Read `summary.json` to distinguish translation
failures from an infrastructure failure; version 2 is `completed_with_translation_failures`.

```text
<run-id>/
    settings.json, environment.json, summary.json, review.csv
    bundle/metadata evidence is also retained at the job's working root
    engine/                   build settings/log, binary hash, server log/properties
    first/sidoarjo_substantive/
    five/<packet-id>/
        01_inputs/            packet, permitted translator input
        02_translation/       instructions, messages, rendered prompt, token IDs,
                              request, original HTTP response and generated text,
                              parsed representation, validation, memory samples
        05_final/             copies of complete, structurally valid initial outputs
        run.json              case outcome and generation measurements
```

Failed or incomplete cases have no accepted final representation. Their available
responses and `failure.json` remain in place. No response is repaired or stripped of
Markdown/thinking text just to make it parse. Requests use the same UTF-8 JSON bytes
saved on disk. Transport failures are not counted as zero-cost successful generations.

`review.csv` combines initial runtime measurements with empty source-review fields:

- Completion/structure: response stop reason, valid JSON, declared references and groups.
- Meaning: omissions, additions, wrong actors/items/events/claims, changed negation,
  intention, time, attribution or grounds. Cite source passage and statement IDs.
- Efficiency: generation wall time, engine-reported decode tokens/s, and sampled GPU
  memory. Loading/download/build time is separate. Memory is device-wide usage sampled
  once per second, including the resident model and other device processes; it is not
  an exact allocation peak. A short peak between samples can be missed.

Review source -> SPO first. Leave unassessed meaning fields blank rather than treating
structural validity as a quality score. The preliminary Sidoarjo run and the fresh
five-case Sidoarjo run belong to different phases and must not be silently substituted.

## References and reproducibility

- ggml-org. *llama.cpp*, pinned source commit
  [`620d2225cc436ab0b001e3200e590e3b286ef9ab`](https://github.com/ggml-org/llama.cpp/tree/620d2225cc436ab0b001e3200e590e3b286ef9ab)
  (release v0.7.0). [CUDA build instructions](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md),
  [HTTP server/template/tokenization API](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).
- Unsloth AI. *Qwen3.5-4B-GGUF*,
  [Q8_0 file](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/blob/e87f176479d0855a907a41277aca2f8ee7a09523/Qwen3.5-4B-Q8_0.gguf).
  [Qwen 3.5 inference guide](https://unsloth.ai/docs/models/qwen3.5).
- Kaggle. *Kaggle CLI*, local version 2.2.4.
  [Authentication](https://github.com/Kaggle/kaggle-cli/blob/main/docs/README.md#authentication),
  [kernel commands](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md),
  [metadata](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md).

Changing model, quantization, templates, numerical settings or engine revision creates
a new condition. Fine-tuned weights can later use the same execution/evaluation procedure
after a supported export, with the baseline and fine-tuned conditions matched explicitly.
