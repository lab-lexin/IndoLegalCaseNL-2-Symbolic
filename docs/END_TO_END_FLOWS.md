# End-to-end flows

Status: design, 3 December 2026. Nothing here is implemented yet. "Today" describes the
repository as read on that date.

Goal: every thesis result can be set up again from commands alone. Nobody moves a folder,
edits a generated file or copies a run ID by hand. It does not have to be one run or the
same commands we typed. It has to be the same setup.

## The whole chain

```mermaid
flowchart TD
    XML[XML corpus] --> D1[1 audit]
    D1 --> D2[2 plan batches]
    D2 --> D3[3 sectionize, Luna]
    D3 --> D4[4 export packets]
    D4 --> D5[5 screen]
    D5 --> D6[6 split]
    D6 --> D7[7 select 100 + 100]

    D7 -->|test_100| T1[8 serve + translate, RQ1 and RQ2]
    D7 -->|train, validation| S1[9 plan teacher batches]
    S1 --> S2[10 teacher generation]
    S2 --> S3[11 prepare W0 and W1 targets]
    S3 --> S4[12 tokenize and profile]
    S4 --> S5[13 train]
    S5 --> S6[14 export 4 checkpoints]
    S6 --> S7[15 translate validation_100]
    S7 --> S8[16 choose checkpoint]
    S8 -->|test_100| S9[17 translate test_100, RQ3]

    T1 --> E1[18 reconstruct]
    S9 --> E1
    E1 --> E2[19 judge]
    E2 --> E3[20 human review of the judge]
    E2 --> E4[21 scores, tables, figures]
    E3 --> E4
```

## Two ways to run a flow

A hosted model or an agent does not give the same answer twice. So each flow has two modes.

| Mode | Model, agent and human steps | What it proves |
| --- | --- | --- |
| `replay` | read the saved outputs we publish | the thesis numbers follow from the saved outputs. Deterministic files are compared by hash. |
| `fresh` | run again | the setup can be repeated. Outputs may differ. |

`replay` is the one that reproduces the thesis. It must pass before we publish. A fresh run
from step 3 gives a different Luna output, and so a different split and a different test100.
A fresh run that should stay comparable starts from the published split files (step 8 or 9).

## Steps today

Kind: **code** is deterministic. **API** costs money. **GPU** needs the DGX. **agent** is a
Codex session. **human** is manual labelling.

| # | Step | Kind | Entry point today | Gap |
| --- | --- | --- | --- | --- |
| 1 | audit | code | `scripts/data/01_audit.py` | none (corpus in `configs/data/corpus.json`) |
| 2 | plan batches | code | `scripts/data/02_plan_batches.py` | none |
| 3 | sectionize | agent | `scripts/data/03_sectionize.md`; `03_sectionize.py` checks the outputs | G2 |
| 4 | export | code | `scripts/data/04_export.py` | G3 |
| 5 | screen | code | `scripts/data/05_screen.py` | none (G4 fixed) |
| 6 | split | code | `scripts/data/06_split.py` | none |
| 7 | select holdouts | code | `scripts/data/07_holdouts.py` | none |
| 8 | serve + translate | GPU | `scripts/rq/03_run_rq2.py`, `04_run_rq1.py` | none (run IDs fixed in `configs/rq{1,2}/runs.json`) |
| 9 | plan teacher batches | code | `scripts/sft/01_plan_batches.py` | none |
| 10 | teacher generation | API | `scripts/sft/02_generate.py` | none (G6 fixed) |
| 11 | prepare targets | code | `scripts/sft/03_prepare.py` | none |
| 12 | tokenize and profile | code | `scripts/rq3/02_profile.py` | none |
| 13 | train | GPU | `scripts/rq3/03_train.py` | none (G8 fixed) |
| 14 | export checkpoints | GPU | `scripts/rq3/04_export.py` | none (G9 fixed) |
| 15 | translate validation | GPU | `scripts/rq3/05_validate.py` | none |
| 16 | choose checkpoint | code | `scripts/rq3/05_validate.py` | none |
| 17 | translate test100 | GPU | `scripts/rq3/06_test.py` | none |
| 18 | reconstruct | API | `scripts/eval/01_reconstruct.py` | none (G5, G10 fixed) |
| 19 | judge | API | `scripts/eval/02_judge.py` (SubQ) | none |
| 20 | judge review | human | `manual_judge_review/{sample,report}.py` | run names are constants in the script |
| 21 | scores and figures | code | `scripts/eval/03_score.py`; figures in the thesis repository | none (G11 fixed) |

## Gaps

Steps 1-7 (8 December): `scripts/data/run_all.py` runs them with settings in
`configs/data/`. Run in a scratch copy from the corpus and our Luna outputs, it gave
byte-identical audit CSVs, batch lists, packets, screening decisions and split lists.
G1 and G4 below are fixed; see `docs/DATA_PREPARATION.md`.

Steps 9-11 (8 December): `scripts/sft/run_all.py` runs them with settings in
`configs/sft/`. Our 21 teacher run folders were copied once into the planned layout
`data/sft/theft/silver_generation/<batch>/` (see `data/sft/theft/ASSEMBLY.md`);
`prepare` on it gives `train.jsonl` and `validation.jsonl` byte-identical to the DGX's.
The published `prepared/` stays the DGX's own, because training records pin it by hash.
G6 is fixed for new runs; see `scripts/sft/README.md`.

Step 8 (8 December): `scripts/rq/run_all.py` installs the vLLM environment, downloads the
four models and runs RQ2 and RQ1 with fixed run IDs; settings in `configs/rq1/`,
`configs/rq2/`, `configs/serving/models/`. a2 is the entities-first fix only. Our runs keep
their names; `configs/rq{1,2}/runs.json` maps each condition to its folder.
`scripts/check_prompt_replay.py` rebuilt all 3,681 recorded calls of the nine thesis runs
with today's code, byte-identical. Development configs moved to `configs/archive/`.

Steps 12-17 (8 December): `scripts/rq3/run_all.py` for the four final configs only;
settings in `configs/rq3/`. Generated server profiles, experiments and plans go to
`work/rq3/`; the run names equal ours. On our data it recomputes the four checkpoint
choices (e20, e15, e05, e15) and finds the test runs done.

Steps 18, 19 and 21 (8 December): `scripts/eval/run_all.py` reconstructs, judges with SubQ
and scores the 13 conditions listed in `configs/evaluation/conditions.json`; settings in
`configs/evaluation/`. On our data it rebuilds all 13 reconstruction configs equal to ours,
rebuilds every judge input equal to the saved one, recomputes the SubQ labels from the
saved answers, and gives `summary.json`, `decisions.csv`, `elements.csv` and `stages.csv`
identical to the thesis copies (SubQ and Decider). The SubQ records moved from
`work/judge_subq/` into `runs/evaluation/`; superseded runs (Jev v10, TokenRouter, Decider
v13) are in `runs/archive/evaluation/`. The Decider keeps its runs and configs and has no step.

Broken now:

- **G4 (fixed 8 December). Screening cannot run.** `data_preparation/screening.py` fingerprints
  `spo_legal/packets.py` and three files in `spo_legal/translation/shared/`. The refactor
  moved all four. The validators it calls are imported from the new places, so only the
  file list is wrong.
- **G1 (fixed 8 December, builder 0.9.4). A new sectionizer batch cannot start.** `build_packet.py` lists
  `spo_legal/packets.py` among the files it archives. The file is gone. The archived code
  and the module names in `frozen_runtime.py` have to follow the new layout
  (`spo_legal/checks/inputs/packet.py`). Old batches carry their own code and are not affected.
- **G12. Installing the package is incomplete.** `pyproject.toml` leaves out
  `spo_legal.checks` and `spo_legal.inputs`, and names `spo_legal.correction`, which no
  longer exists. `README.md` still describes correction. Running from the checkout is unaffected.

Manual today:

- **G2. Luna is run by a Codex session**, not by a script. The saved `selection.json` files
  make the rest deterministic, but `build_packet.py` refuses a case that was already built,
  so packets cannot be rebuilt from saved selections. Needed: a rebuild mode that writes to
  a new place and compares.
- **G3. Export uses folder names we fixed by hand**, such as `theft_001/run_001`. The export
  also dropped 20 cases whose worker had no finish time. That is an accident of record
  keeping, so a fresh run would not repeat it. Replay does, from the saved records.
- **G5 (fixed 8 December, except the review). Run IDs are typed and copied.** The translation
  run ID was typed on the command line, then copied into `reconstruct_groups.py` and
  `results_report.py`. Now the evaluation steps take it from `configs/rq{1,2}/runs.json` and
  the RQ3 checkpoint choice. The judge run names are still copied into
  `manual_judge_review/sample.py` (step 20, not yet tidied).
- **G6 (fixed 8 December). Teacher batches were repaired by hand.** `train_005_rest`, `train_006_r2` and
  `train_008_rest` were written by hand. Two attempts were moved to `superseded/`. Four
  records were edited to `client_aborted`. The recorded reasons are code changes during
  generation, which make resume refuse, and one killed process. HTTP 402 and 403 failures
  are resumable in place when the code has not changed. Now `02_generate.py` runs every
  batch in `batches.csv` and resumes an unfinished one in place, and our history sits in
  the planned layout.
- **G7. The final batch list is written out twice**, in `configs/sft/prepare_zs.json`
  and `prepare_fs.json`. Kept: the two differ only in prompt style and outputs.
- **G8 (fixed 8 December). The RQ3 chain is in `work/`**, which is not in git. It contains our paths, our
  queue lock and one model name.
- **G9 (fixed 8 December). An export edits a config.** The chain writes the export hash into
  `configs/serving/sft-final/*.json` with `sed` (`FILL_AFTER_EXPORT`). A run should not
  change its own config. The hash belongs in a generated profile in the run folder.
- **G10 (fixed 8 December). Generated files are stored as configs.** Reconstruction and judge
  runs wrote `<id>.json`, `<id>_inputs.json` and `<id>_excluded.json` into
  `configs/experiments/evaluation/`. Those of our final runs stay there as the record their
  runs hash; step 18 rebuilds and compares them, and writes any new one to `work/eval/`.
  The SubQ judge keeps its inputs in its run folder (`pairs/`).
- **G11 (fixed 8 December). The numbers were computed in the thesis repository**, with run
  names as constants. Now `scripts/eval/03_score.py` does it from
  `configs/evaluation/conditions.json`, RQ3 included; the thesis `results_report.py` calls it.
- **G13 (lock files added 8 December). Environments exist only on the DGX**
  (`work/serving/environments/vllm032`, `work/training/unsloth-environment`). Their
  `pip freeze` lists are now in `configs/environments/`.
- **G14 (hosted 9 December). Data needed for replay is not in git**: audit, batch lists,
  sectionizer outputs, XML snapshots, packets, teacher runs, translation/evaluation runs,
  labels. This is intended. It is on Hugging Face
  (`nano1410/NL2SPO-indo-criminal-theft`), one archive per folder at its own path;
  `configs/publish/manifest.csv` keeps the hashes here and `scripts/fetch_data.py`
  puts a group in place. Not hosted: development runs, superseded judges, the Decider
  runs, the manual review labels (later).

## Target

### One flow file per result

A flow lists steps. A step names its tool, its settings file and the steps it reads. It
never names a folder made by another step.

```json
{
  "format_version": 1,
  "name": "rq2",
  "steps": [
    {"id": "translate", "tool": "translate", "config": "configs/experiments/rq2/plan.json"},
    {"id": "reconstruct", "tool": "reconstruct", "from": "translate", "config": "configs/evaluation/reconstruction.json"},
    {"id": "judge", "tool": "judge", "from": "reconstruct", "config": "configs/evaluation/judge.json"},
    {"id": "scores", "tool": "scores", "from": ["translate", "reconstruct", "judge"], "config": "configs/analysis/rq2.json"}
  ]
}
```

| Flow | Steps | Reads |
| --- | --- | --- |
| `data_theft` | 1-7 | XML corpus |
| `sft_dataset` | 9-12 | `data_theft` |
| `rq1` | 8, 18, 19, 21 | `data_theft` (a3 on four models) |
| `rq2` | 8, 18, 19, 21 | `data_theft` (a0, a1, a2, a3, b1, c1 on Qwen 9B) |
| `rq3` | 13-19, 21 | `data_theft`, `sft_dataset` |
| `judge_review` | 20, 21 | `rq2` |

Q9-a3 belongs to both `rq1` and `rq2`. It is one shared step and runs once.

### One command

```bash
python -m flows plan rq2              # show steps, inputs, outputs, cost; run nothing
python -m flows run rq2               # run the next unfinished code steps
python -m flows run rq2 --allow gpu   # also GPU steps (same for api, agent, human)
python -m flows run rq2 --mode replay # use published outputs, compare hashes
python -m flows status rq2
```

Rules:

- The runner only starts existing tools and records what they produced. It does not copy
  their logic. Each tool still works alone.
- A step is finished when its own record says so, not because a folder exists. A translation
  run whose status is `failed` can be finished: 100 cases ran and some gave no SR.
- Repeating a command continues. A finished step is skipped only if its config, code and
  input hashes are unchanged.
- GPU, API, agent and human steps stop the flow unless they were allowed.
- Retries stay inside the same step folder and are recorded. No `_rest`, `_r2` or
  `superseded/` folders.
- Generated configs go to the step's output folder, never to `configs/`.
- The code lives in a top-level `flows/`. Files under `spo_legal/` and `scripts/` are part
  of every run's resume fingerprint, so a runner placed there would stop running
  experiments from resuming each time it is edited.

### Folders

```text
configs/
  flows/            one file per flow
  data/             audit, export, splits, holdouts
  experiments/      rq1/ rq2/ rq3/        translation settings
  sft/              teacher plan, prepare, training recipe
  evaluation/       reconstruction, judge
  serving/ connections/ generation/
  archive/          development configs, kept for the record
flows/              the runner
data/
  nl_packets/theft/v1/
  sft/theft/        silver_generation/ prepared/ tokenized/
runs/<flow>/<step>/ outputs of steps 8 and 13-21, plus flow.json
```

`data/sft/theft` needs no moving in a fresh run. `prepare_sft_dataset_creation.py` already
writes to the plan's `data_root`, and the batch runner to `<data_root>/silver_generation/`.
Setting `data_root` to `data/sft/theft` gives the final layout directly.

Our existing 21 batches enter this layout once, with an import script. It copies the batches
named in `prepare_theft_final_zs.json`, checks every hash, and writes `cases.csv` with one row
per planned case (split, outcome, prompt version, original batch). After that, `prepare`
reads the same folder in both modes. The import is for our history only and is not part of
any flow.

### Where today's configs go

| Today | Target |
| --- | --- |
| `data_preparation/` | `data_theft` |
| `rq2-realigned/` without `a2_staged_core` | `rq2` |
| `rq2-realigned-slm/*/a3` | `rq1` |
| `evaluation/*-recon-deepinfra`, `*-jev10` | generated by `rq1` and `rq2` |
| `sft-dataset-creation-v027/plan.json` | `sft_dataset` |
| `sft-dataset-creation/batches`, `-v027/batches` | generated by `sft_dataset` |
| `prepare_theft_final_*`, `qwen35_9b_final_*`, `sft-final/` | `rq3`: 4 recipes; the 48 experiment and 16 serving files become one template x 4 checkpoints |
| `rq2/`, `rq2-one-case/`, `slm-default/`, `workflow-study/`, `rq3/`, `sft-inference/`, `sft-clean/`, `jev_v*`, `decider_*`, `evaluation_*`, `*-tokenrouter*`, `*-opendesign*`, `extra_a5` | `archive/`, unless the thesis reports it |

## Checks that a flow works

1. `data_theft` replay in a clean clone gives the same `train.csv`, `validation.csv`,
   `test.csv`, `validation_100.csv` and `test_100.csv` as ours. The paths inside the CSVs are
   relative, so the files can be compared directly.
2. `sft_dataset` replay gives the same `train.jsonl` and `validation.jsonl` as the DGX's
   `final_*_v001` (1,236 train, 160 validation). Provenance files differ in paths only.
3. `rq1` and `rq2` replay from saved runs give the same `summary.json` numbers as the thesis.
4. `rq3` replay gives the same chosen checkpoint and the same scores.

## What stays inexact

- Teacher: hosted model at temperature 1.0. 303 of the 1,236 train targets used prompts 0.26
  and 933 used 0.27. A fresh `sft_dataset` uses 0.27 for all, so it is a different dataset.
- Fine-tuned weights: same data, seed and recipe, but identical weights are not guaranteed.
- Local translation: sampled at temperature 0.7 with concurrent requests.
- Reconstruction and judge: hosted models that can change or disappear.

## Order of work

1. Fix G4, G1 and G12, then replay `data_theft` in a clean clone.
2. Import the SFT batches, then replay `sft_dataset`.
3. Build `flows/` with the code steps only.
4. `rq1` and `rq2`: replace copied run IDs (G5, G10), and bring the score script here (G11).
5. `rq3`: move the chain out of `work/` (G8, G9), and add its reconstruction and judging.
6. Lock files for the two DGX environments (G13).
7. Archive configs, trim docs, publish data.

`screening.py` and the sectionizer scripts are outside the resume fingerprint.
`pyproject.toml` is inside it. Do G12, and every edit under `spo_legal/` or `scripts/`, after the
running RQ3 and evaluation runs finish. Parts of steps 4 and 5 wait for the same reason.

## Increment note

Read: source, configs and saved records. Run: read-only scripts that list files, count saved
cases and look for missing paths. Not run: any project code, tests, models or git changes.
