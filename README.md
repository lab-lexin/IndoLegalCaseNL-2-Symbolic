# Indonesian judicial reasoning to SPO

This standalone research prototype translates **explicit Indonesian judicial
reasoning** into an SPO-based symbolic representation (SR). A separate model
verbalizes the SR without seeing the original passage; optional judging compares
that reconstruction with the selected source. Mechanical validity, reconstruction
quality and semantic faithfulness are separate findings.

The input is a prepared packet with ordered passages and article/element
membership. Translation includes every prepared element, including Ad 1 when
present. External packet context is retained for inspection but excluded from
translation requests. No legal inference, verdict prediction or missing premises
are part of the translation task.

## Get our data

The data and every run the thesis uses are on Hugging Face
([nano1410/NL2SPO-indo-criminal-theft](https://huggingface.co/datasets/nano1410/NL2SPO-indo-criminal-theft)):

```text
python scripts/fetch_data.py [data|sft|rq3|translation|eval]
```

Each group is unpacked at its own path and checked against
`configs/publish/manifest.csv`. With all groups in place, every step below finds its
work done and makes no model call. [REPRODUCE.md](REPRODUCE.md) goes through the chain
step by step: where to use our output and where to run the step again. `configs/publish/hosting.json` lists what is hosted;
`scripts/publish/pack.py` builds the upload.

## Prepare the data

From the indo-law XML corpus to the packets and the train/validation/test lists:

```text
python scripts/data/run_all.py
```

Settings are in `configs/data/`. See [scripts/data/README.md](scripts/data/README.md)
for the corpus download, the Luna outputs and what each step reads and writes.

## Run an experiment

Use Python 3.10+ from this folder. The runtime uses the standard library; installing
with `python -m pip install .` is optional. Copy `.env.example` to an ignored
`.env.local` and supply the credentials required by the selected model provider.
Env files are read only when explicitly supplied.

Choose an experiment JSON under `configs/experiments/`, checking its input
selection, models, generation settings and fresh output destination before running:

```powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/gemini_direct.example.json --env-file .env.local
```

This command submits the configured model requests. Local model servers are started
independently; an experiment uses an existing connection rather than loading weights.
See [serving instructions](spo_legal/serving/README.md). The thesis translation
runs (RQ1, RQ2) have their own steps; see below.

To inspect progress from another terminal without submitting requests:

```powershell
python -B -X utf8 scripts/run_experiment.py --watch runs/development/<experiment-id>
```

`--progress plain` gives periodic text; `--progress json` emits events for a new
run. Existing output roots are refused. Saved-SR reconstruction can append to a
terminal translation run when its config explicitly selects `target_run`;
existing downstream attempts are not overwritten.

## Run the RQ1 and RQ2 translations

On a Linux machine with an NVIDIA GPU:

```text
python scripts/rq/run_all.py
```

It installs the pinned vLLM environment, downloads the four models and runs RQ2 (six
workflows on Qwen3.5-9B) and RQ1 (a3 on three smaller models) over `test_100`.
Settings are in `configs/rq1/`, `configs/rq2/` and `configs/serving/models/`. See
[scripts/rq/README.md](scripts/rq/README.md).

## Make the SFT teacher data

From the train and validation splits to the fine-tuning pairs:

```text
python scripts/sft/run_all.py
```

Settings are in `configs/sft/`. With our teacher outputs in `data/sft/theft/`, it
makes no model calls; without them, step 2 runs the teacher on OpenRouter (paid).
See [scripts/sft/README.md](scripts/sft/README.md).

## Fine-tune (RQ3)

```text
python scripts/rq3/run_all.py
```

Trains the four fine-tuned models (labelled trees or final SR, zero- or few-shot
prompt), picks each one's checkpoint on `validation_100` and translates `test_100`
once. Needs the GPU setup of the RQ steps and the prepared pairs above. Settings are
in `configs/rq3/`; see [scripts/rq3/README.md](scripts/rq3/README.md). The `training`
package (prepare, profile, train, export) and its history are described in
[the SFT implementation guide](docs/SFT_IMPLEMENTATION.md).

## Reconstruct, judge and score

```text
python scripts/eval/run_all.py
```

Writes every final SR of the 13 thesis conditions back to text (DeepSeek v4.1 Flash),
judges it against the source with SubQ Snap 1.3 (prompt v14.3) and writes the Chapter 4
scores and report. With our runs in place it makes no call and checks that the saved
configs, judge inputs and labels follow from the runs. Settings are in
`configs/evaluation/`; see [scripts/eval/README.md](scripts/eval/README.md).

## Translation methods

All methods target SR v0.2: one shared object dictionary and ordered element
sections containing statements and AND/OR groups.

| Config value | Model work | Deterministic work afterward |
| --- | --- | --- |
| `direct` | One call returns the final SR | Check fixed sections and SR structure |
| `direct_compiled` | One call returns labeled property trees | Compile represented edges/groups, declare explicit literals, check retention and SR structure |
| `staged` | Five calls: entities, references, division, unpacking, pending labels | Check each handoff, compile trees and assemble the SR |

Each workflow's prompt and example selection live in `translation/prompt_templates/`.
Ten shared story files contain the input/output views used by those selections.
a0 and a1 use all ten stories. a2 combines the relevant five-call selections by
story. a3 keeps its original examples for the five calls. See the
[example map](docs/PROMPTING.md#current-example-banks) and
[RQ1/RQ2 steps](scripts/rq/README.md).

`translation.validation_mode` is `strict` by default. In `observe`, usable
outputs with audit failures may continue to a diagnostic final SR. Errors and
unavailable checks remain recorded. Unusable structure still blocks dependent
work. Any error-bearing SR is saved as a candidate, not accepted or passed to
reconstruction/judging. Observation requires correction off.

## Find the code

| Folder/file | Owns |
| --- | --- |
| [execution/experiment.py](spo_legal/execution/experiment.py) | Configured entry point and operation dispatch |
| [execution/runners/](spo_legal/execution/runners/) | Case, batch, reconstruction, evaluation, continuation and comparison workflows |
| [execution/progress/](spo_legal/execution/progress/) | Display, saved-state snapshots and ETA |
| [execution/reports/](spo_legal/execution/reports/) | Case summary rows and usage totals |
| [inputs/](spo_legal/inputs/) | Manifest/packet reading and the fixed-section translation input |
| [checks/](spo_legal/checks/) | Every check, by boundary: inputs, each call's handoff, final SR, correction, reconstruction, judging ([index](docs/CHECKS.md)) |
| [translation/](spo_legal/translation/) | The six workflows (`workflows/`), one file per model call (`steps/`), the step runner and SR compilation |
| [models/](spo_legal/models/) | Provider adapters, recorded calls, generation controls, retries and streaming |
| [artifacts/](spo_legal/artifacts/) | Run recording and deterministic output layout |
| [representation/](spo_legal/representation/) | Final SR parsing, versions and provider schemas |
| [correction/](spo_legal/correction/) | Optional restricted final-SR reference repair |
| [reconstruction/](spo_legal/reconstruction/) | Source-free verbalization |
| [evaluation/](spo_legal/evaluation/) | Judge configuration, prompts, backends and aggregation |
| [serving/](spo_legal/serving/) | Independent model download, server lifecycle and connection export |

Start with the [code guide](docs/CODEBASE.md) to follow one run and see concrete
examples of the checks; [CHECKS.md](docs/CHECKS.md) lists every check code. Source quote alignment is audited once at division and
reused later. Connector wording is a model responsibility: no deterministic
word-list rule claims to prove its meaning or argument count.

## Inspect outputs and research boundaries

Reconstruction saves element-owned sentence records alongside plain prose. Judging
uses one call per case with binary, partial or granular styles. The full selected
reasoning/reconstruction is supplied together; one response contains separate
results for every element, with evidence restricted to the matching element. See
[evaluation configuration and artifacts](docs/EVALUATION_EXECUTION.md).

Evaluation backends are separate: `llm` retains the generative judge and is the
default; `jev` uses OpenRouter Decisions for granular labels and probabilities
without written reasons. Both reuse the same element-scoped inputs and rollups.
The saved-four-case Jev profile is prepared but unrun; see the evaluation guide.
This increment has source inspection only; no tests or model calls were run.

Each case retains `01_inputs`, `02_translation`, `03_reconstruction`,
`04_evaluation`, `05_final` and `run.json` as applicable.
[The artifact guide](runs/README.md) explains each stage's files. Historical runs
retain their original versions, paths and bytes.

Read [the SR conventions](docs/SYMBOLIC_REPRESENTATION.md),
[the translation design](docs/TRANSLATION_PIPELINE_DESIGN.md),
[its realization history](docs/TRANSLATION_PIPELINE_REALIZATION.md) and
[the prompt guide](docs/PROMPTING.md) for research context.
[The experiment plan](docs/EXPERIMENT_SYSTEM_PLAN.md) covers configuration;
[data preparation](data_preparation/) remains a separate upstream workflow.

Source alignment, tree-to-SPO retention and valid JSON do not establish faithful
translation. Fluent reconstruction and judge agreement are supporting evidence,
not a proof of equivalence. Preserve literal `_unk_`, stated qualification,
attribution and temporal direction; review those against actual source passages.

The current refactor received source/import-path inspection only. No automated
tests, compilation, prompt/example execution or model/server runs were performed.
