# SFT silver dataset, trial cohort theft_v027_tokenrouter

The v027 protocol (a3 `staged`, prompts 0.27, the same checks and manifests) with the
teacher served free by TokenRouter instead of OpenRouter. This is a trial: keep the
cohort name with every case and compare it with the OpenRouter batches before using
any of it as training data.

| | theft_v027 (OpenRouter) | theft_v027_tokenrouter (this folder) |
| --- | --- | --- |
| Model | `deepseek/deepseek-v4.1-flash-1017`, DeepInfra fp8, no fallbacks | `deepseek/deepseek-v4.1-flash-1017-free`; returned name must be `deepseek-ai/DeepSeek-V4.1-Flash-1017` (provider and precision not published) |
| Endpoint | `openrouter.ai/api/v1` | `api.tokenrouter.com/v1` via `chat_endpoint`, key `TOKENROUTER_API_KEY` |
| Prompts, temperature 1.0, max_tokens 262144, few-shot, schema output | yes | identical |
| Reasoning, Entities/References/Division/Labels | effort none | none, sent as `thinking: {"type": "disabled"}` |
| Reasoning, Unpack | effort **low** | **TokenRouter's default** (no reasoning field sent). TokenRouter ignores `reasoning.effort` and rejects top-level `reasoning_effort`, so "low" cannot be requested |
| Schema | `strict` | `strict`; Unpack's edge tuple (`prefixItems`) becomes a two-item array, edge order checked locally (as OpenDesign) |
| Stream guard, retries | on (256/32/256/128), 3 attempts | the same |

Known risk: on 30 November TokenRouter sometimes served plain `deepseek-v4.1-flash`;
such calls fail with `returned_model_identity_mismatch` (deliberately not aliased).

## Run

Smoke first (2 cases, free):

~~~powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation-v027-tokenrouter/tokenrouter_smoke.json --env-file .env.local
~~~

Then the batch:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation-v027-tokenrouter/batches/train_013.json --env-file .env.local
~~~

`continuable`: after Ctrl+C (press once and let it drain), repeat the same command.
Do not change `spo_legal/` or `scripts/` while a batch runs.
