# SFT silver dataset, cohort theft_v027_opendesign

The v027 protocol (a3 `staged`, prompts 0.27, the new checks, the same manifests)
from `train_009` on, with the teacher served by the OpenDesign Cloud gateway instead
of OpenRouter. v027 itself stops at train_008 (its last 40 cases, HTTP 402, were not
rerun).

| | theft_v027 (OpenRouter) | theft_v027_opendesign (this folder) |
| --- | --- | --- |
| Model | `deepseek/deepseek-v4.1-flash-1017` on DeepInfra fp8 | `deepseek-v4.1-flash` (plain name, no snapshot or aliases accepted) |
| Endpoint | `openrouter.ai/api/v1` | `amr-link.open-design.ai/v1` via `chat_endpoint`, key `OPENDESIGN_API_KEY` |
| Prompts, temperature 1.0, max_tokens 262144, reasoning none / Unpack low | yes | identical (verified request by request) |
| Schema | `strict` | `strict` (`strict_schema` in the connection); Unpack's edge tuple (`prefixItems`, refused by the gateway in strict mode) becomes a two-item array of relation-or-target; the edge order is checked locally |
| Reasoning | `reasoning: {effort}` (none; Unpack low), text returned | the same request field (`reasoning_format: openrouter` in the connection), text returned in `reasoning.txt`; low measured at about half of high |

The gateway does not publish which snapshot or precision it serves, so this is a
separate teacher setup: keep the cohort name with every case. Smoke runs:
`data/sft/opendesign_smoke/` (003: `succeeded`; 004: resume accepted with no new calls; 005, the final setup:
`succeeded_with_findings`, Unpack 24,818 reasoning tokens at "low", inside OpenRouter's
range). The only request differences from v027 are the model name, OpenRouter's own
routing field and the Unpack tuple rewrite.

## Run

~~~powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/sft-dataset-creation-v027-opendesign/batches/train_009.json --env-file .env.local
~~~

then `train_010.json` … `train_018.json` and `validation_all.json`. Every batch is
`continuable`: after an interruption, repeat the same command. Do not change
`spo_legal/` or `scripts/` while a batch runs.

Watch:

~~~powershell
python -B -X utf8 scripts/run_experiment.py --watch data/sft/theft_v027_opendesign/silver_generation/train_009 --progress plain
~~~
