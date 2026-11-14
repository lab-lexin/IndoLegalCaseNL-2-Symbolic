# Default-weight SLM test100 configurations

There are four models and exactly three active experiment configs per model:

| Model folder | Staged | Direct to trees | Direct to final SR |
| --- | --- | --- | --- |
| qwen35_4b | staged.json | direct_compiled.json | direct.json |
| qwen35_9b | staged.json | direct_compiled.json | direct.json |
| gemma4_e4b | staged.json | direct_compiled.json | direct.json |
| sea_lion45_e2b | staged.json | direct_compiled.json | direct.json |

Staged makes five calls and compiles the final SR in code. Direct_compiled asks
for complete objects and property trees in one call, then code compiles the SR.
Direct asks for final objects/sections/SPOs in one call. All methods produce the
same final SR format; their intermediate contracts differ.

All 12 configs select data/nl_packets/theft/v1/splits/test_100.csv, use evaluation
purpose, eight concurrent cases, few-shot/schema output, observation, thinking
off, no correction and no reconstruction/judging. Ordinary case failures do not
stop other cases. Observation can retain failed diagnostic candidates; structural
acceptance is not semantic acceptance.

All models use pinned original BF16 weights and remaining_context output allowance.
Qwen keeps its native 262,144-token combined window; Gemma/SEA-LION keep 131,072.
Output allowance is context minus the entire stage prompt, not a second independent
window. Sixteen GiB KV cache does not guarantee eight maximum-length contexts fit.
Qwen sampling stays temperature 0.7/top-p 0.8/top-k 20/presence penalty 1.5.
Gemma/SEA-LION stay temperature 1.0/top-p 0.95/top-k 64/presence penalty 0.
Repetition penalty is 1.0, min-p 0 and seed 42 throughout.

The source currently supplies staged v0.26, direct_compiled v0.2 and direct v0.12.
A config name does not freeze code/prompts; actual versions and hashes are recorded
in each run. No translation/evaluation calls were made during this preparation.

## Run an individual configuration

Prepare that model's server once, then submit any of its three configs separately.
The model identifier below must be one of the four folder names above.

Open a persistent terminal on DGX:

~~~bash
tmux new-session -s slm-engine -c "$HOME/projects/IndoLegalCaseNL-2-Symbolic"
~~~

Inside that session, choose the model and start it:

~~~bash
MODEL=qwen35_4b
ENGINE_PYTHON="$PWD/work/serving/environments/vllm032/bin/python"
LAUNCH="$MODEL-test100-c8-20261112-001"

"$ENGINE_PYTHON" scripts/start_model.py \
  --config "configs/serving/slm-default/$MODEL.json" \
  --run-dir "work/serving/servers/slm-default/$LAUNCH" \
  --connection-output "work/serving/connections/slm-default/$LAUNCH.json"
~~~

Wait for ready and detach with Ctrl-B, D. In a separate persistent terminal,
enter the same project directory and run the chosen method, for example:

~~~bash
./work/serving/environments/vllm032/bin/python scripts/run_experiment.py \
  --config configs/experiments/slm-default/qwen35_4b/direct_compiled.json
~~~

Replace the model folder/method as needed. All three configs for one model use
the same prepared connection. These standalone commands leave the server loaded.
To stop it, use the serving stop command with that launch's run directory.

All 12 configs enable `execution.continuable: true`. Rerun the same command with
the same experiment ID to resume. Set it to false before a new experiment to
require a fresh output directory. This option currently covers translation-only,
correction-off runs for all three methods; downstream reconstruction/judging has
its separate saved-SR workflow.

Resume verifies code, prompt/example assets, selection and packet hashes, model
checkpoint/serving identity and inference settings against resume_contract.json.
A changed setup requires a new experiment ID. A replacement server may have a
new session, credential reference, endpoint and connection-file path, but must
serve the same pinned checkpoint/profile and context capacity. Rebinding the
connection is allowed; changing sampling, concurrency or translation settings is not.

Completed cases are skipped. Cases interrupted midway run before untouched cases.
For staged translation, committed responses before the interrupted stage are
reused and their deterministic handoffs checked again; only the unfinished call
is repeated. For either direct method, an interrupted call restarts that call;
a completely saved response can instead be reused to finish compilation/checks.
Partial token streams are retained for inspection, never continued as a response.

A terminal invalid output, candidate or output-limit failure counts as a finished
experimental outcome, not a reason to resample automatically. Transport/storage
failures and interrupted work remain unfinished and can resume on the next launch.
Each attempt has a new folder under the same cNNNN case directory; old artifacts
and all actual call usage remain recorded. Replayed responses add no model usage.
run.json records resume_terminal, attempt_number and resume_source; stage-level
completion.json commits the request/response hashes. Batch summary.json includes
unfinished_packet_ids, while prior coordinator summaries are in sessions/.

An uncertain request is not blindly resubmitted: the previous engine must be
confirmed stopped. For a standalone run, stop only your previous server, launch
a fresh matching server, rebind its connection and rerun the experiment command.
Do not stop another user's server. Connections exported before this feature have
no server_run provenance and cannot prove uncertain-call termination automatically.
Legacy experiments without a resume contract are refused rather than guessed.

## Run staged and direct SR for one model

Use one of the four plans in configs/experiment_plans/slm-default/. It loads the
model, checks both configs, runs staged -> direct (final SR), verifies shutdown
and finishes. Direct_compiled stays available as a standalone config and is not
included in these plans. See [the plan guide](../../experiment_plans/README.md).
The single-experiment commands above remain independent of that option.

## Retired configuration history

Obsolete train5, pilot, split50 and earlier test100 configurations were moved
outside this active folder to deprecated/configs/slm-default-before-three-methods-20261112T134641Z/.
Its retired_configs.json maps original paths to archived bytes and SHA256 hashes.
The earlier two-model remaining_staged_test100 plan is archived there too.
Historical experiment outputs, input packets, environments and weight caches
were not moved, overwritten or rewritten.
