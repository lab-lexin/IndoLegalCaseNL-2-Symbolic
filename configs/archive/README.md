# Archived configs

Development configs kept for the record. They are not used by the thesis runs as
published and are not maintained. Paths written inside them refer to their original
places (for example `configs/serving/rq2/...` is now `configs/archive/serving/rq2/...`),
so they do not run from here without editing.

Moved here on 8 December 2026:

| Folder | What it was |
|---|---|
| `experiments/rq2-realigned/` | The RQ2 workflow configs. a0, a1, a2 (`a2_staged_core_entities_first`), a3, b1, c1 were copied to `configs/rq2/`; the old `a2_staged_core` (superseded by the entities-first fix) and `extra_a5_staged_coreference` (not in the thesis) stay only here |
| `experiments/rq2-realigned-slm/` | a0, a1, a3 per small model; a3 was copied to `configs/rq1/` |
| `experiments/rq2/`, `rq2-one-case/` | RQ2 before the 22 November prompt realignment, and one-case checks |
| `experiments/slm-default/` | First small-model runs (13 November), default settings |
| `experiments/workflow-study/` | Early workflow comparisons |
| `experiment_plans/rq2/` | All RQ2/RQ1 plans, including `qwen35_9b_r2_realigned_extra_a5_test100.json` |
| `experiment_plans/slm-default/`, `serving/slm-default/` | Plans and server profiles of the first small-model runs |
| `serving/rq2/` | Server profiles; the four `*_kv24_shared.json` used by the thesis runs were copied to `configs/serving/models/` |

Fine-tuning (RQ3), moved the same day:

| Folder | What it was |
|---|---|
| `training/` | Every training recipe; the four `qwen35_9b_final_*.json` were copied to `configs/rq3/training/`. `qwen35_9b_final_w0_zs_resume.json` is the resume config the chain wrote after the 3 December kill |
| `experiments/sft-final/`, `experiment_plans/sft-final/`, `serving/sft-final/` | The configs our four final runs used: 32 experiments, 24 plans, 16 server profiles. The profiles hold the export hashes that `run_sft_final.sh` wrote with `sed`; `scripts/rq3/` now generates them in `work/rq3/`. Its README is the design note of the final runs. The `valrest` plans were never run |
| `experiments/sft-clean/`, `experiment_plans/sft-clean/`, `serving/sft-clean/` | The earlier clean-data runs (25-30 November), compared on test100: development results |
| `experiments/rq3/`, `experiments/sft-inference/`, `experiment_plans/{rq3,sft}/`, `serving/{rq3,sft}/` | The 303-pair pilot (17 November) |

`scripts/archive/prepare_slm_experiment.py` wrote the `slm-default` experiment copies.
`scripts/archive/rq3/` holds the DGX chain of the final runs (`run_sft_final.sh`,
`pick_checkpoint.py`, `free_file_cache.py`), copied from `work/training/`.
