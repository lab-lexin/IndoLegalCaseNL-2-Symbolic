# How a translation is evaluated

An SR cannot be compared with the court's text directly, so it is first written back
into text. A judge then compares that text with the court's text, element by element.
How to run it: [scripts/eval/README.md](../scripts/eval/README.md).

## 1. Reconstruction

Every case that finished with a final SR is reconstructed by DeepSeek v4.1 Flash
(OpenRouter, DeepInfra fp8, temperature 0, reasoning off). The model gets the SR only,
not the source, with the prompt in
[reconstruction/prompt_templates/verbalizer.md](../spo_legal/reconstruction/prompt_templates/verbalizer.md).
It answers with one block of sentences per element section
([reconstruction/schema.py](../spo_legal/reconstruction/schema.py)).
[checks/reconstruction.py](../spo_legal/checks/reconstruction.py) checks that the blocks
name the SR's elements in the SR's order; if they do not, the case is not judged.

A case without a final SR is not reconstructed. It scores 0 in the "all 100" view.

## 2. Judge input: one pair per element

[evaluation/units.py](../spo_legal/evaluation/units.py) builds the judge's input from
the packet, the SR and the reconstruction. For each element it takes every source
passage the translator got, heading lines included, and the reconstruction sentences
of that element. It joins them by element ID only, never by position or similarity.
The pairs are saved in each judge run under `pairs/`.

## 3. Judge questions

The judge is SubQ Snap 1.3, prompt v14.3. One request is sent per element, directly to
SubQ or, for G2-a3, through OpenRouter (`configs/evaluation/judge_openrouter.json`).
[evaluation/jev/questions.py](../spo_legal/evaluation/jev/questions.py) builds it from
the shared rules
([reconstruction_judge.md](../spo_legal/evaluation/jev/prompt_templates/reconstruction_judge.md))
and one question per text unit:

| Dimension | One question per | Asks |
|---|---|---|
| Completeness | source passage | Is everything the passage says also said in the sentences, about the same people and things, and as exactly and as surely? |
| Support | reconstruction sentence | Is everything the sentence says also said in the source passages, about the same people and things, and no more exactly or surely? |

Each answer is `pass`, `partial` or `fail`; the option texts are in
[criteria.json](../spo_legal/evaluation/jev/prompt_templates/criteria.json). The request
holds only the judged element, so another element's passages cannot count as support.
The rules, options and question texts together have one hash, recorded in
`configs/evaluation/judge.json`; the judge step stops if the code gives another.

The author's manual labels, kept outside git, were used to write and check these rules.

## 4. Scores

Pass counts 1, partial 0.5 and fail 0. A decision's score is the mean over its units;
a condition's score is the mean over decisions. Completeness and support are reported
separately, in two views:

- **All 100**: every decision of `test_100`; a decision without a judged SR scores 0.
- **Judged**: only the decisions with a judged SR.

95 % intervals are percentile bootstrap intervals over decisions (2,000 resamples,
seed 7). Paired differences compare every condition with Q9-a3, and each fine-tuned
model with its untuned baseline (Q9-a0 or Q9-a1). The code is
[scripts/eval/03_score.py](../scripts/eval/03_score.py).

## What the scores do not show

A pass means the judge found the same meaning in the reconstruction. It does not prove
the SR is faithful. The judge can also be lenient about extra detail in the support
questions.
