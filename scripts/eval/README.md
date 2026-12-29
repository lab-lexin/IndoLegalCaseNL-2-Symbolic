# Evaluation: reconstruct, judge and score the 14 conditions

Each final SR is written back to text by a model that does not see the source. A
judge then compares that text with the source passages, element by element. The
scores, token counts and report of Chapter 4 come from these runs.

```text
python scripts/eval/run_all.py
```

runs the three steps in order and skips what is already done. Every step and
`run_all.py` also take condition codes or prefixes (`python scripts/eval/run_all.py G2-a3`);
the scores of named conditions go to `runs/report/selected/subq/`. Python 3.11+, from
any folder, on Linux or Windows. No GPU is needed.

Before this, the translation runs must be finished: RQ1/RQ2 (`scripts/rq/`) and RQ3
(`scripts/rq3/`).

| Step | Script | Reads | Writes | Model calls |
|---|---|---|---|---|
| 1 reconstruct | `01_reconstruct.py` | each condition's translation run, `configs/evaluation/reconstruction.json` | `runs/evaluation/<prefix>-test100-recon-deepinfra/` | **yes, paid** (OpenRouter, one call per case with a final SR) |
| 2 judge | `02_judge.py` | the reconstruction run, `configs/evaluation/judge.json` | `runs/evaluation/<prefix>-test100-subq-snap13/` | **yes, paid** (SubQ, one request per element) |
| 3 score | `03_score.py` | all of the above | `runs/report/subq/` (`--out` to change it) | no |

## The conditions

`configs/evaluation/conditions.json` lists them. The translation run comes from
`configs/rq1/runs.json` and `configs/rq2/runs.json` (our run if it is there, else the
fresh one) or, for RQ3, from the checkpoint chosen in `scripts/rq3/`. With our data:

| Code | RQ | Translation run (`runs/evaluation/`) | Prefix |
|---|---|---|---|
| Q9-a0 | RQ2 | `rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_01` | `rq2-q9b-a0` |
| Q9-a1 | RQ2 | `rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_02` | `rq2-q9b-a1` |
| Q9-a2 | RQ2 | `rq2-q9b-realigned-a2fix-test100-001_qwen35_9b_01` | `rq2-q9b-a2fix` |
| Q9-a3 | RQ2, RQ1 | `rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_04` | `rq2-q9b-a3` |
| Q9-b1 | RQ2 | `rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_01` | `rq2-q9b-b1` |
| Q9-c1 | RQ2 | `rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_02` | `rq2-q9b-c1` |
| Q4-a3 | RQ1 | `rq2-slm3-realigned-a3-test100-001_qwen35_4b_01` | `rq2-q4b-a3` |
| G4-a3 | RQ1 | `rq2-slm3-realigned-a3-test100-001_gemma4_e4b_01` | `rq2-gemma4-e4b-a3` |
| G2-a3 | RQ1 | `extra-g2-a3-test100-001_gemma4_e2b_01` | `extra-g2-a3` |
| SL-a3 | RQ1 | `rq2-slm3-realigned-a3-test100-001_sea_lion45_e2b_01` | `rq2-sealion-e2b-a3` |
| Q9FT-a0-zs | RQ3 | `rq3-final-w0-zs-e05-test100-001_qwen35_9b_final_w0_zs_e05_01` | `rq3-final-w0-zs` |
| Q9FT-a0-fs | RQ3 | `rq3-final-w0-fs-e15-test100-001_qwen35_9b_final_w0_fs_e15_01` | `rq3-final-w0-fs` |
| Q9FT-a1-zs | RQ3 | `rq3-final-w1-zs-e20-test100-001_qwen35_9b_final_w1_zs_e20_01` | `rq3-final-w1-zs` |
| Q9FT-a1-fs | RQ3 | `rq3-final-w1-fs-e15-test100-001_qwen35_9b_final_w1_fs_e15_01` | `rq3-final-w1-fs` |

The prefixes are the names of our runs; a fresh run writes into the same folders.

## Two ways to run it

**With our runs.** `python scripts/fetch_data.py translation eval` puts our runs in
`runs/evaluation/` (the RQ3 checkpoint choice is recomputed from the validation runs
in `translation`). Then `run_all.py`
makes no call. It rebuilds each reconstruction config from its translation run and
checks it equals ours, rebuilds each judge input and checks it equals the saved one,
recomputes the labels from the saved SubQ answers, and writes the report.

**A fresh run.** Copy `.env.example` to `.env.local` and set `OPENROUTER_API_KEY` and
`SUBQ_API_KEY` (or set them in the environment). Reconstruction uses temperature 0,
but a hosted model is not guaranteed to repeat itself, so the texts, and the labels,
can differ a little from ours. If a step stops, run the same command: reconstruction
resumes from its last finished case and judging reuses every answer already saved.

## Step 1: reconstruct

Only cases that completed with a final SR are reconstructed. The config of each run
has three files: the experiment, `_inputs` (one entry per reconstructed case) and
`_excluded` (the other cases, which score 0 in the "all 100" measures). For our runs
these are the files in `configs/experiments/evaluation/`; their hashes are in each
run's `experiment.json`. For G2-a3 and for any other translation run
they are built from the run and written to `work/eval/reconstruction/`.

Settings (`configs/evaluation/reconstruction.json`): DeepSeek v4.1 Flash 1017 through
OpenRouter, DeepInfra fp8 only, no fallbacks; temperature 0, reasoning off; up to
65,536 output tokens; timeout 600 s; 4 cases at a time.

## Step 2: judge

Settings (`configs/evaluation/judge.json`): SubQ Snap 1.3 at
`https://api.subq.ai/v1/systemone`, prompt v14.3. For each element, one request asks
two kinds of question: is each source passage covered by the reconstruction
(completeness), and is each reconstruction sentence supported by the source
(support). Every answer is `pass`, `partial` or `fail`. The questions are built by
`spo_legal/evaluation/jev/questions.py`; if their version or template hash differs
from `judge.json`, the step stops.

G2-a3 was judged by the same model with the same questions through OpenRouter, with
Subquadratic as the only provider (`configs/evaluation/judge_openrouter.json`; its entry in
`conditions.json` names that file). To compare the two routes, all 216 requests of SL-a3 were
sent through OpenRouter as well: 1,824 of 1,837 labels (99.3 %) equal the direct answers.

```text
runs/evaluation/<prefix>-test100-subq-snap13/
  pairs/<packet_id>.json             the judge input: per element, the source passages
                                     and the reconstruction sentences
  answers/<packet_id>/<element>.json SubQ's raw answer, with its token usage
  evaluation_records.json            the labels per case and element
  summary.json                       cases, labels and tokens of the run
```

Our 14 runs: 991 cases, 4,684 requests, 21.2 million input tokens (SubQ reports no
output tokens).

## Step 3: score

Pass 1, partial 0.5, fail 0, averaged over the units of a decision, then over
decisions. Two views: "all 100" (a decision without a judged SR scores 0) and
"judged" (only decisions with one). 95 % intervals: percentile bootstrap over
decisions, 2,000 resamples, seed 7. Paired differences: every condition against
Q9-a3, and each RQ3 student against its untuned baseline (Q9-a0 or Q9-a1).

`--judge decider` scores a second judge instead (Perplexity Decider v1.3, prompt v14.3). Its runs
were deprecated on 10 December and are read from
`deprecated/evaluation_20261210/runs/evaluation/<prefix>-test100-decider-v14-3`. It is not used
in the thesis.

The thesis report (`analysis/results/` in the thesis repository) is this step with
`--out`.

On 10 December, the SubQ runs of Q9-a0, Q9-a1, Q9-a2 and Q9-a3 were replaced by a repeat
run of the same requests (author's decision; Q9-a0 and Q9-a1 gave identical answers, Q9-a2
identical labels, Q9-a3 differed on 18 of 451 requests). The report is
`runs/report/subq/`.

## Earlier judging

Everything superseded is in `deprecated/evaluation_20261210/`; its `MOVES.csv` lists each
item's previous location. It holds:

- the first SubQ runs of Q9-a0..a3 (`*-subq-snap13-first-run`), replaced by the repeat run;
- the Perplexity Decider v1.3 runs with prompt v14.3 (`*-decider-v14-3`) and their configs;
- Jev 1.14 with questions v10 (`*-jev10`, the judge of thesis versions up to v33), the free
  TokenRouter reconstruction with the Decider (`*-recon-tokenrouter-decider*`, `*-rejudge-429`)
  and the Decider with prompt v13 (`*-decider-v13`), with their configs;
- their judge inputs (`work/judge_pairs/`) and the superseded scripts (`judge_subq.py`,
  `score_subq.py`, `judge_groups.py`, `reconstruct_groups.py`).

The SubQ records of the other nine conditions judged directly were first written by `judge_subq.py` under
`work/judge_subq/` and moved to `runs/evaluation/` unchanged on 8 December (file hashes
compared); `pairs/` and `summary.json` were added then. Their `source_inputs` still names the
Decider input list they read.
