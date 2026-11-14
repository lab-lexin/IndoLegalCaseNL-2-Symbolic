# Staged and direct SR plans, one model at a time

There are four independent plans:

| Model | Plan in slm-default/ |
| --- | --- |
| Qwen 4B | qwen35_4b.json |
| Qwen 9B | qwen35_9b.json |
| Gemma E4B | gemma4_e4b.json |
| SEA-LION | sea_lion45_e2b.json |

Each plan loads only its selected model, runs its two selected-test100 configs
in the listed order, then shuts down and finishes:

~~~text
Check selected inputs and fresh destinations
  -> load the selected model once
  -> check both configs against its ready connection
  -> staged: 100 cases
  -> direct (direct to final SR): 100 cases
  -> stop and verify that owned server has exited
  -> finish
~~~

Thus each plan covers 200 case/method combinations for the same 100 cases.
Direct-to-tree configurations remain available for standalone runs but are excluded
from these plans.
The four plans do not automatically chain to one another. All conditions use
eight concurrent cases, maximum remaining-context output, few-shot/schema output,
observe and thinking off. Correction, reconstruction and judging are disabled.
Model-specific sampling remains in each normal experiment config.

The ordinary single-experiment runner and manual engine preparation remain
available; see [the experiment guide](../experiments/slm-default/README.md).

## Check or run

Open tmux in the project directory:

~~~bash
tmux new-session -s slm-methods -c "$HOME/projects/IndoLegalCaseNL-2-Symbolic"
~~~

Inside that session, choose exactly one model identifier from the table:

~~~bash
MODEL=qwen35_4b
ENGINE_PYTHON="$PWD/work/serving/environments/vllm032/bin/python"

"$ENGINE_PYTHON" scripts/run_experiment_plan.py \
  --config "configs/experiment_plans/slm-default/$MODEL.json" \
  --run-id "$MODEL-methods-20261113-001" \
  --plan-only
~~~

The plan-only command checks real manifests/source links and previews the two
jobs. It creates no outputs, starts no server and sends no model requests.
To execute, remove --plan-only:

~~~bash
"$ENGINE_PYTHON" scripts/run_experiment_plan.py \
  --config "configs/experiment_plans/slm-default/$MODEL.json" \
  --run-id "$MODEL-methods-20261113-001"
~~~

No separate server-start command is needed for this option. The plan creates a
fresh serving directory and exported connection and binds them in saved copies
of the two experiment configs. Original configs remain unchanged. Run one
automatic plan per workspace; manual standalone serving remains separate.

The first RAM/disk check occurs before creating the plan output directory, so an
initial resource refusal does not consume the run ID. Startup requires 64 GiB
available RAM. Existing servers on the chosen port are never stopped implicitly.
Each model's normal startup checks apply again. Cached weights/environment are
reused. All four plans enable top-level `continuable: true`: repeat the same
command and --run-id after interruption. A new ID starts an independent plan.
Setting continuable to false requires fresh destinations and disables resumption.

## Progress and records

Plan phases, elapsed time and experiment destinations are recorded atomically in
work/experiment_plans/<run-id>/summary.json, with events.jsonl alongside it.
That folder contains the serving-profile snapshot, server logs/records and the
two bound experiment configs. Actual experiments retain their ordinary
runs/evaluation/<run-id>_<model-id>_01 (staged) and _02 (direct SR) directories.
Each uses normal batch/case progress and heuristic ETA. Detach with Ctrl-B, D.

Ordinary terminal case failures, including diagnostic candidates, do not prevent
the next method from running when every case was processed. A finished plan with
such failures reports completed_with_case_failures and exit code 2. Invalid
representations remain unaccepted and unjudged.

Incomplete/interrupted batches, uncertain request termination, invalid config,
changed source/config dependencies, failed startup or unconfirmed shutdown halt
the plan. Only this plan's identity-verified processes are stopped. Ctrl-C/SIGTERM
uses normal batch draining and then cleanup. Keep source/configs stable while running:
recorded hashes are checked between jobs, not during every in-flight request.

## Resume the same plan

Repeat its exact run command with the same --run-id. The plan checks its recorded
source/config/packet dependencies before changing any server. It skips finished
experiments/models, resumes existing unfinished experiments before untouched ones,
and prioritizes interrupted cases within each batch. Terminal invalid model outputs
remain finished outcomes; interruption and infrastructure failures remain unfinished.
The plan applies its continuable setting to both saved experiment configs.

For example, if staged finished and direct SR stopped on case 37, the next
launch resumes direct SR. It does not repeat staged.
Successful stage responses are replayed into a new attempt and checked again;
the model is called only at the unfinished boundary. A partial direct response
restarts its single call. This does not resume token-by-token generation.

Each server reload uses a fresh servers/<launch-id> folder and log. Previous
connection records and plan sessions are archived, and prior case attempts stay
intact. On recovery, only a previous server recorded inside this same plan may
be shut down after acquiring the exclusive plan lock; unrelated servers are left
alone. Shutdown must be confirmed before uncertain requests can be resubmitted.
Changing code, prompts, data, model profile or experiment settings requires a new
run ID. Old plans without the new continuation records cannot be adopted.
The change from three methods to two changes the plan setup: use a fresh run ID
for these revised plans, rather than resuming an earlier three-method plan.

The detailed case/checkpoint behavior is in the
[experiment guide](../experiments/slm-default/README.md).

The former remaining_staged_test100 two-model plan was retired to the dated
deprecated/configs archive; it is no longer an active default.
