# RQ1 and RQ2: translating test_100 with local models

RQ2 compares six translation workflows on Qwen3.5-9B. RQ1 runs the a3 workflow on
four smaller models; the Qwen3.5-9B a3 result comes from RQ2. All read the 100
decisions in `data/nl_packets/theft/v1/splits/test_100.csv` (made by `scripts/data/`).

```text
python scripts/rq/run_all.py
```

runs the four steps in order and skips what is already done. Each step is also its
own script. It needs Linux, an NVIDIA GPU with CUDA 13.0 at `/usr/local/cuda-13.0`, and
Python 3.11-3.14 to start with. Our runs used an NVIDIA GB10 with 121 GiB of memory
shared by CPU and GPU; each server takes 24 GiB of KV cache and starts only with 48 GiB of
memory free.

| Step | Script | Writes | Time on our machine |
|---|---|---|---|
| 1 install | `01_install.py` | `work/serving/environments/vllm032/` (vLLM 0.32.0, torch 2.13.0+cu130; 8 GB) | about 1 hour |
| 2 download | `02_download.py` | `work/serving/cache/weights/` (5 models, 63 GB) | depends on the network |
| 3 RQ2 | `03_run_rq2.py` | `runs/evaluation/rq2-test100-001_qwen35_9b_01` ... `_06` | about 57 hours |
| 4 RQ1 | `04_run_rq1.py` | `runs/evaluation/rq1-test100-001_<model>_01` | about 21 hours |

Steps 2, 3 and 4 also take names: `02_download.py gemma4_e2b`, `03_run_rq2.py a3`,
`04_run_rq1.py gemma4_e2b`. A condition run this way is its own run, in the folder that
`configs/rq{1,2}/runs.json` lists as `single`.

Steps 3 and 4 start the model server, run, and stop the server; nothing else needs
starting by hand. If a run stops (power, a killed process), the same command resumes
it. A changed config makes the resume refuse (`plan_resume_setup_changed_use_new_run_id`);
then set a new `run_id` in `configs/rq{1,2}/runs.json` and rename the `fresh` folders there to match.

If Hugging Face asks for a login (Gemma models often need their licence accepted
first), set `HF_TOKEN` before step 2. Watch a running translation from a second terminal:

```text
python scripts/run_experiment.py --watch runs/evaluation/rq2-test100-001_qwen35_9b_01 --progress plain
```

## Settings

| File | Holds |
|---|---|
| `configs/rq2/a0.json` ... `c1.json` | One workflow each: `direct` (a0), `direct_compiled` (a1), `staged_core` (a2), `staged` (a3), `staged_element` (b1), `staged_progressive` (c1); few-shot, schema output, `observe` checks, no correction; 8 cases at a time |
| `configs/rq1/<model>_a3.json` | a3 for each smaller model |
| `configs/rq{1,2}/plan.json` | Which models and workflows run, in order |
| `configs/rq{1,2}/runs.json` | The fixed run ID, and for each condition the folder a fresh run writes and the folder of our published run |
| `configs/serving/models/<model>.json` | Hugging Face repository and pinned revision, vLLM server settings (context, 24 GiB KV cache, 8 sequences) |
| `configs/generation/qwen35_non_thinking.json`, `gemma4_non_thinking.json` | Sampling: Qwen temperature 0.7, top-p 0.8, top-k 20, presence penalty 1.5; Gemma and SEA-LION temperature 1.0, top-p 0.95, top-k 64; thinking off, seed 42 |
| `configs/environments/vllm032.txt` | The exact package list of our vLLM environment (`pip freeze`) |

The prompts and examples are in `spo_legal/translation/prompt_templates/`, one folder
per workflow; the versions are in `spo_legal/translation/stages.py`.

## Our runs

Our published runs keep the names they were made under; `configs/rq{1,2}/runs.json`
maps each condition to its folder:

| Condition | Our run (`runs/evaluation/`) | A fresh run writes |
|---|---|---|
| RQ2 a0 | `rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_01` | `rq2-test100-001_qwen35_9b_01` |
| RQ2 a1 | `rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_02` | `rq2-test100-001_qwen35_9b_02` |
| RQ2 a2 | `rq2-q9b-realigned-a2fix-test100-001_qwen35_9b_01` | `rq2-test100-001_qwen35_9b_03` |
| RQ2 a3, RQ1 Qwen3.5-9B | `rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_04` | `rq2-test100-001_qwen35_9b_04` |
| RQ2 b1 | `rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_01` | `rq2-test100-001_qwen35_9b_05` |
| RQ2 c1 | `rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_02` | `rq2-test100-001_qwen35_9b_06` |
| RQ1 Qwen3.5-4B | `rq2-slm3-realigned-a3-test100-001_qwen35_4b_01` | `rq1-test100-001_qwen35_4b_01` |
| RQ1 Gemma-4-E4B | `rq2-slm3-realigned-a3-test100-001_gemma4_e4b_01` | `rq1-test100-001_gemma4_e4b_01` |
| RQ1 Gemma-4-E2B | `extra-g2-a3-test100-001_gemma4_e2b_01` | `rq1-test100-001_gemma4_e2b_01` |
| RQ1 SEA-LION-4.5-E2B | `rq2-slm3-realigned-a3-test100-001_sea_lion45_e2b_01` | `rq1-test100-001_sea_lion45_e2b_01` |

`rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_03` is the first a2 run. Its first call's
response schema listed references before entities while the prompt asks for entities
first; a2 was run again with the schema fixed (`a2fix`), and only that run is used.

With our runs in `runs/evaluation/` (`python scripts/fetch_data.py translation`), steps 3
and 4 report them done and start nothing.

### Checks that a rerun asks the same thing

- The configs in `configs/rq1/` and `configs/rq2/` give the same workflow, prompt
  style, check mode, model, temperature, sampling file, output limit, concurrency and
  case list as each published run recorded in its `experiment.json`; the five server
  profiles are byte-identical to those the runs' plans recorded.
- `python scripts/check_prompt_replay.py <run> ...` rebuilds every recorded model call
  of a run with the current code, from the run's own saved inputs, and compares the
  system text, user text and response schema byte for byte. All calls of all ten
  published runs match (4,078 calls). The first a2 run differs only in
  its first call's schema, which is the fix above.

### What a fresh run will not repeat exactly

The models sample (Qwen at temperature 0.7, Gemma and SEA-LION at 1.0) with eight
cases at a time on one server, so the outputs, and therefore the scores, vary from
run to run. The setup, prompts and inputs are the same.

## Where things were on our machine

Everything is under the project folder (`~/projects/IndoLegalCaseNL-2-Symbolic`):

```text
work/serving/environments/vllm032/   vLLM venv (installation.json, resolved-requirements.txt)
work/serving/cache/weights/          model weights, Hugging Face cache layout
work/experiment_plans/<run_id>/      one folder per plan: its record, the server logs,
                                     the connection the runs used
runs/evaluation/<run_id>_<model>_NN/ the translation runs
```

`work/` is not in git. The fine-tuning environment (`work/training/unsloth-environment`,
package list in `configs/environments/unsloth.txt`) belongs to the SFT part.
