# Indonesian judicial reasoning to SPO

Code for the undergraduate thesis on translating the explicit reasoning of Indonesian
theft case decisions into a symbolic representation (SR) built from subject-predicate-object
(SPO) statements.

A small language model reads the court's reasoning for each element of the charged
article and writes the SR. A second model then writes the SR back into text without
seeing the source, and a judge compares that text with the court's reasoning, element by
element. A translation scores well only when the SR keeps what the court said.

## The experiment

All conditions translate the same 100 unseen decisions (`test_100`):

| Question | Conditions | What changes |
|---|---|---|
| RQ1 | Q9-a3, Q4-a3, G4-a3, G2-a3, SL-a3 | The model: Qwen3.5-9B, Qwen3.5-4B, Gemma 4 E4B, Gemma 4 E2B, SEA-LION v4.5 E2B, all with the staged workflow (a3) |
| RQ2 | Q9-a0, Q9-a1, Q9-a2, Q9-a3, Q9-b1, Q9-c1 | The workflow on Qwen3.5-9B: one call (a0, a1) or several calls (a2, a3, b1, c1) |
| RQ3 | Q9FT-a0-zs, Q9FT-a0-fs, Q9FT-a1-zs, Q9FT-a1-fs | Qwen3.5-9B fine-tuned on teacher translations, for a0 and a1, with a zero-shot or few-shot prompt |

That makes 14 conditions; Q9-a3 is shared by RQ1 and RQ2. The workflows:

| Code | Workflow | Model calls |
|---|---|---|
| a0 | `direct` | One call returns the final SR |
| a1 | `direct_compiled` | One call returns labelled trees; code compiles them into the SR |
| a2 | `staged_core` | Three calls: entities and references, division, unpacking with labels |
| a3 | `staged` | Five calls: entities, references, division, unpacking, labels |
| b1 | `staged_element` | As a3, with one unpacking call per element section |
| c1 | `staged_progressive` | As a3, with a draft unpacking and an expansion call when targets are pending |

In the staged workflows, code checks each call's output before the next call and
compiles the trees into the SR.

Every SR is reconstructed by DeepSeek v4.1 Flash and judged by SubQ Snap 1.3 (prompt
v14.3) as pass, partial or fail per element.

## Quick start

Python 3.11 or newer, from this folder. The data, SFT and evaluation steps need no
package install.

Our data and every run in the thesis are on Hugging Face
([nano1410/NL2SPO-indo-criminal-theft](https://huggingface.co/datasets/nano1410/NL2SPO-indo-criminal-theft)).
To rebuild the Chapter 4 scores from our runs:

```text
python scripts/fetch_data.py translation eval
python scripts/eval/run_all.py
```

This makes no model call. It checks that the saved reconstruction configs and judge
inputs follow from the runs, then writes the scores and an HTML report to
`runs/report/subq/`.

To score one condition, add its code: `python scripts/eval/run_all.py G2-a3`.

[REPRODUCE.md](REPRODUCE.md) lists six paths, from checking the scores (no GPU, no key) to
fine-tuning again, with the commands for all conditions and for a single one.

## The steps

Each step is a folder of numbered scripts with a `run_all.py`. A finished step is
skipped, and a stopped step continues when run again with the same command.

| Step | Folder | Makes | Needs |
|---|---|---|---|
| 1 Data | [scripts/data/](scripts/data/README.md) | Packets of the court's reasoning per element; train, validation and test splits | The indo-law XML corpus |
| 2 Teacher data | [scripts/sft/](scripts/sft/README.md) | Fine-tuning pairs from the teacher's a3 translations | OpenRouter key |
| 3 RQ1, RQ2 | [scripts/rq/](scripts/rq/README.md) | Translations of `test_100` by the local models | Linux, NVIDIA GPU |
| 4 RQ3 | [scripts/rq3/](scripts/rq3/README.md) | Four fine-tuned models, their chosen checkpoints and translations | Linux, NVIDIA GPU |
| 5 Evaluation | [scripts/eval/](scripts/eval/README.md) | Reconstructions, judge labels, scores and report | OpenRouter and SubQ keys |

Keys go in an ignored `.env.local`; copy [.env.example](.env.example).

## Layout

| Folder | Holds |
|---|---|
| `configs/` | Every setting the steps read, one folder per step, plus `publish/` for the hosted files |
| `scripts/` | The step folders above, `fetch_data.py`, and the experiment entry points they call |
| `spo_legal/` | Translation workflows, model adapters, checks, reconstruction, judge questions, model serving |
| `training/` | Fine-tuning: prepare pairs, profile, train, export |
| `data_preparation/` | Corpus audit, Luna sectionizer, packet export, screening and splits |
| `analysis/` | The thesis numbers and figures beyond the score report ([README](analysis/README.md)) |
| `data/`, `runs/` | Inputs and outputs; not in git, fetched from Hugging Face ([data](data/README.md), [runs](runs/README.md)) |

## Documentation

- [REPRODUCE.md](REPRODUCE.md): the six paths, and each step in detail.
- [docs/CODEBASE.md](docs/CODEBASE.md): how a translation run moves through the code.
- [docs/SYMBOLIC_REPRESENTATION.md](docs/SYMBOLIC_REPRESENTATION.md): the SR format and its conventions.
- [docs/PROMPTING.md](docs/PROMPTING.md): the prompts and examples of each workflow.
- [docs/EVALUATION.md](docs/EVALUATION.md): reconstruction, judge questions and scoring.
- [docs/CHECKS.md](docs/CHECKS.md): every check code, generated from the code.

## Limits

A valid SR that passes every check is not proof of a faithful translation, and a pass
from the judge is evidence, not proof, that the reconstruction says what the court said.
The hosted models, the teacher and the Luna sectionizer do not answer the same way twice,
so a rerun of those steps gives different outputs from ours.
