# Model serving and shared experiment execution

Serving loads a checkpoint and exposes an authenticated chat endpoint. Translation,
correction and reconstruction use that endpoint through `models/adapters/chat_endpoint/`
and the ordinary `execution/` runner. Serving contains no legal prompts or SR acceptance
rules. Calling Gemini does not require vLLM, PyTorch or a GPU.

The 28 October integration is implemented and reviewed statically only. The earlier
Qwen 4B pilot established that the original environment could serve/generate on Spark;
it does not verify this new adapter or the refactored launch path. No deployment,
installation, model call, fixture execution or automated test accompanied this change.

## Choose the configuration

| Configuration | Responsibility |
| --- | --- |
| `configs/serving/qwen35_4b_bf16.json` and `qwen35_9b_bf16.json` | Pinned weights, backend/environment, device, context, memory and resource guard settings. |
| A connection file | Endpoint, served model, credential reference, declared capabilities and model/launch identity. |
| `configs/generation/qwen35_thinking.json` or `qwen35_non_thinking.json` | Explicit thinking and sampling controls for experiment calls. |
| Existing run flags | Packet, direct/staged procedure, prompt style, temperature, output ceiling, timeout, correction and requested reconstruction. |

The project-wide experiment configuration and per-stage connection routing remain
the next shared-framework increment. The options here are integration points for it,
not another experiment scheduler. One selected endpoint currently serves all requested
model stages in a run. Selecting different providers per stage is not implemented.

These editable configs live in the project checkout. For an installed wheel outside
the checkout, provide copied configuration paths explicitly. Default serving profiles
are Qwen 3.5 BF16 only; Gemma/SEA-LION family launch support and local fine-tuned/LoRA
loading remain separate work. The HTTP adapter can call a separately served compatible
model when its connection describes the actual supported controls and identity.

## Start serving, then export the connection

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

Inside tmux, launch the model using a fresh server-record directory:

```bash
"$ENGINE_PYTHON" -m spo_legal.serving serve \
  --profile configs/serving/qwen35_4b_bf16.json \
  --run-dir "$SERVER_RUN"
```

Wait for `ready`, then detach with Ctrl-b followed by d. In a second terminal, define
the paths again and export a connection to a fresh path:

```bash
"$ENGINE_PYTHON" -m spo_legal.serving connection \
  --run-dir "$SERVER_RUN" \
  --output "$PWD/work/serving/connections/qwen-integrated-001.json"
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
"$ENGINE_PYTHON" -m spo_legal.execution.batch \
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
