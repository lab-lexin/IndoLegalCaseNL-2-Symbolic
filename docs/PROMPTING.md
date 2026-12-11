# Prompts

Every model call of a workflow gets its instructions from one folder under
[spo_legal/translation/prompt_templates/](../spo_legal/translation/prompt_templates/):

| Workflow | Folder | Calls |
|---|---|---|
| a0 `direct` | `a0-Coreference_Division_Unpack_FinalSPO` | one: the final SR |
| a1 `direct_compiled` | `a1-Coreference_Division_Unpack_Label` | one: labels and trees |
| a2 `staged_core` | `a2-Coreference-Division-Unpack_Label` | Entities+References, Division, Unpack+Label |
| a3 `staged` | `a3-Entities-References-Division-Unpack-Label` | Entities, References, Division, Unpack, Label |
| b1 `staged_element` | `b1-Entities-References-Division-UnpackBySection-Label` | as a3, Unpack once per section |
| c1 `staged_progressive` | `c1-Entities-References-Division-DraftUnpack-ExpandTargets-Label` | as a3, Unpack as a draft plus an optional expansion |

In a folder name, hyphens separate calls and underscores join tasks done in one call.
Each folder has `prompt.md`, with one `<!-- call: Name -->` section per call, and
`examples.json`, which picks the story views each call shows.

## How a request is built

[translation/prompting.py](../spo_legal/translation/prompting.py) builds each call:

- **System text:** the call's section of `prompt.md`, plus the selected examples when the
  prompt style is `few-shot` (`zero-shot` shows none).
- **User text:** the call's input as JSON: the prepared sections of the packet (fixed
  section IDs, headings and ordered passages) for the first call, or the checked output
  of the earlier calls for later ones. Text outside the element sections is not sent.
- **Response schema:** with `output_mode: schema`, the call's JSON schema
  ([translation/schemas.py](../spo_legal/translation/schemas.py)) is sent as structured
  output.

The run saves `system.txt`, `user.txt`, `request.json` and the raw response for every
call, with the prompt version, the instruction hash and the example IDs and hashes.
[scripts/check_prompt_replay.py](../scripts/check_prompt_replay.py) rebuilds every saved
call from the saved inputs and checks it is byte-identical to what was sent.

The prompt versions are in [translation/stages.py](../spo_legal/translation/stages.py):
a3's five calls are v0.27, and every other workflow copies a3's shared text (realigned
on 22 November 2026).

## Examples

The examples are fictional and live in one shared bank,
[prompt_templates/examples/](../spo_legal/translation/prompt_templates/examples/). No
real case output is shown to the model.

| Story | What it demonstrates |
| --- | --- |
| 01 Defendant and Adi | Mentions of two people with distinct identities |
| 02 Black camera | A concrete item, a simple action and the literal unknown token |
| 03 Ambiguous `dia` | Preserve an unresolved pronoun |
| 04 Camera and house suffixes | Supported `-nya` references with different possessors |
| 05 Coconut fruit and tree | Keep the fruit distinct from the tree |
| 06 Apparent ownership | Preserve apparent ownership. Division uses the two-passage version, and other selected views use the extension where applicable. |
| 07 Warehouse and crate | Keep a dependent qualifier attached to its action |
| 08 Handover across lines | Preserve a cross-passage purpose and sequence |
| 09 Six-passage handover | Preserve multi-section reasoning and explicit links |
| 10 Two alternative actions | Preserve OR between two actions. |

| Workflow | Examples the model receives |
| --- | --- |
| a0 Direct SR | All ten stories, original text → final SR |
| a1 Compiled direct | The same ten stories, original text → labelled trees |
| a2 Three calls | Coreference uses the five distinct stories from Entities and References. Division uses the four Division examples. Unpack with labels uses the four distinct stories from Unpack and Label. |
| a3 Five calls | The original 3 Entities, 3 References, 4 Division, 4 Unpack and 3 Label examples, in their original order |
| b1 Section unpacking | a3's Entities, References, Division and Label selections. Unpacking shows four stories, including two target sections from story 09. |
| c1 Progressive unpacking | a3's Entities, References, Division and Label selections. Draft unpacking shows the same four Unpack stories. Optional expansion has one example from story 09. |


The fine-tuned models (RQ3) see the a0 or a1 prompt, with these examples (`fs`) or
without them (`zs`); see [scripts/rq3/README.md](../scripts/rq3/README.md).

## Generation settings

Sampling is set per model in `configs/generation/` and per experiment in its config
(temperature, output limit, timeout). The local models run with thinking off; see
[scripts/rq/README.md](../scripts/rq/README.md#settings).

## Reconstruction and judge prompts

- Reconstruction: [reconstruction/prompt_templates/verbalizer.md](../spo_legal/reconstruction/prompt_templates/verbalizer.md)
  (v0.12). It gets the SR only and returns sentences per element.
- Judge: [evaluation/jev/prompt_templates/reconstruction_judge.md](../spo_legal/evaluation/jev/prompt_templates/reconstruction_judge.md)
  and `criteria.json` (v14.3).

See [EVALUATION.md](EVALUATION.md).
