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

`scripts/archive/prepare_slm_experiment.py` wrote the `slm-default` experiment copies.
