# Default-weight model engines

Each model has one ready serving profile. All allow eight active sequences and
use pinned original BF16 weights, a 16 GiB KV cache and existing private vLLM 0.32.0.

| Profile | Model | Combined context | Port | Execution |
| --- | --- | ---: | ---: | --- |
| qwen35_4b.json | Qwen/Qwen3.5-4B | 262,144 | 8010 | Compiled |
| qwen35_9b.json | Qwen/Qwen3.5-9B | 262,144 | 8010 | Compiled |
| gemma4_e4b.json | google/gemma-4-E4B-it | 131,072 | 8010 | Eager |
| sea_lion45_e2b.json | aisingapore/Gemma-SEA-LION-v4.5-E2B-IT | 131,072 | 8011 | Eager |

These profiles configure serving only. Generation sampling, input selection and
translation method live in experiment/generation configs. Every stage/request has
a fresh context; remaining_context is computed separately from its complete prompt.

For individual experiments, start the chosen engine and export the connection
named in its three experiment configs. The commands are in
[the SLM experiment guide](../../experiments/slm-default/README.md).
For all three methods with automatic startup/shutdown, use the corresponding
[model plan](../../experiment_plans/README.md).

Startup requires at least 64 GiB available RAM. Runtime monitoring warns below
24 GiB rather than terminating just for low RAM; this does not reserve memory.
Existing environment, cached checkpoints, credentials and other jobs are preserved.
Occupied ports are refused. Different ports permit manual parallel serving when
resources allow, but GPU compute/bandwidth remain shared. The eight-sequence limit
does not guarantee eight maximum-length requests can simultaneously fit the cache.
No model was loaded or benchmarked as part of this preparation.
