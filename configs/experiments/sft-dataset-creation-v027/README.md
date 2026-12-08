# SFT silver dataset, cohort theft_v027

The same teacher, cases and batches as [theft_v026](../sft-dataset-creation/README.md),
with the current a3 setup:

| | theft_v026 (train_001–005) | theft_v027 (this folder) |
| --- | --- | --- |
| Translation | a3 `staged`, prompts **0.26** | a3 `staged`, prompts **0.27** (the RQ2 a3) |
| Checks | old: any intermediate error made a candidate | stop / repair / diagnose ([CHECKS.md](../../../docs/CHECKS.md)) |
| Teacher | DeepSeek v4.1 Flash 1017, OpenRouter deepinfra/fp8, T=1.0, unpacking reasoning low | same |
| Batches | train_001 = rows 1–50, then 100 each | same CSV order and membership (manifests are byte-identical) |

Because the a3 prompt changed (0.26 → 0.27), v027 is a separate cohort, as the
v026 README requires. Do not merge the two without recording which cohort each
case came from.

## Continue

`train_005_rest` holds the 40 train_005 cases (c0060–c0100) that OpenRouter refused
with HTTP 403 in v026. That error usually means the key, credit or model access was
refused, so check the key and credit before starting. Then run, one batch at a time:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation-v027/batches/train_005_rest.json --env-file .env.local
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation-v027/batches/train_006_r2.json --env-file .env.local
~~~

and so on up to `train_018.json`, plus `validation_all.json`.

On 26 November OpenRouter's account balance ran out (HTTP 402, `limit_source:
openrouter_credits`; the key's own limit still had room). `train_008_rest` holds
the 40 train_008 cases (c0059–c0100 with gaps) refused that way: train_008 cannot
resume because four OpenDesign connector files changed after it started (the
OpenRouter route, prompts, checks and settings are unchanged). Its other 60 cases
stay in `silver_generation/train_008/`. The first train_009 attempt (36 refused, 2
interrupted, none answered) was moved to `superseded/train_009_http402_20261126/`,
so `train_009.json` starts from the beginning. After adding credit:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation-v027/batches/train_008_rest.json --env-file .env.local
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation-v027/batches/train_009.json --env-file .env.local
~~~

`train_010` was stopped by killing its process on 30 November (5 cases done, 4 inside
Unpack). A killed process leaves its open call as `request_state: "uncertain"`, and
resume refuses that on Windows/hosted endpoints
(`resume_uncertain_request_requires_confirmed_server_shutdown`). With the client dead
and no local server, nothing can still arrive, so those four Unpack records were set
to `client_aborted` (originals in `superseded/train_010_resume_20261130/`). Resuming
replays Entities, References and Division from their checkpoints and calls only Unpack.

`train_006` stopped after 16 cases on 22 November, before the legacy cleanup
(a0's LLM correction and the old `translation_outcome` retired); the code changed, so
it cannot resume. Run `train_006_r2.json` instead (the same 100 cases, from the
start). `silver_generation/train_006/` stays as the record of that attempt; do not
use it as training data together with `train_006_r2`. Every batch is
`continuable`: after an interruption, repeat the same command. Resuming requires
the same code, so do not change `spo_legal/` or `scripts/` while a cohort is
being generated. A change (even a check) makes the runner refuse to resume
(`resume_setup_changed_use_new_experiment_id`).

To make the whole SFT set one protocol, run `train_001.json` … `train_005.json`
here as well: the same 450 cases, regenerated under 0.27.

Watch progress from a second terminal:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --watch data/sft/theft_v027/silver_generation/train_006_r2 --progress plain
~~~

## Which cases are training targets

`succeeded` and `succeeded_with_findings` cases have `05_final/representation.json`.
`translation_report` in `run.json` lists each case's repairs and diagnostics; filter on
them if you want only clean targets. `failed_final_sr` cases keep `05_final/candidate.json`
and are not targets. Structural success still is not a semantic review.

Prepared with `scripts/prepare_sft_dataset_creation.py --plan configs/experiments/sft-dataset-creation-v027/plan.json`
(no model calls); `train_005_rest` was added by hand from v026's train_005 summary.
