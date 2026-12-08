# Run and inspect element-scoped reconstruction evaluation

## Current boundary

Every judge style uses ONE call per case. The full selected source reasoning and
full reconstruction are sent together, organized as ordered element pairs. ONE
response contains the separate results for every element. Evaluation and evidence
stay within each matching element. The full judgment outside the selected reasoning,
SR and external knowledge are not judge inputs.

Verbalizer v0.12 produces element-owned sentence lists in one source-free call.
The LLM judge uses prompt v0.9 and supports binary, partial and granular styles.
Jev v6 sends one request per element: completeness Choices for its passages, then
support Choices for its sentences, each Choice carrying its own target text. The
LLM prompt keeps the two-pass rubric; Jev's rules describe how to judge ONE
passage or ONE sentence, because each question must stand on the state and its own
instructions (the Decisions docs do not say whether questions see each other).
Omissions are completeness-only, additions support-only; role words and names of
the same participant match even when the element never states the name; pass
means no meaning lost or changed (form differences excluded). The v5 live run
(jev_v5_staged_v027_quality3_matched_r2) raised recall but over-flagged names and
omissions as unsupported; v6 fixed most of that.

Title lines ("ad 1 unsur barang siapa"). `evaluation/units.py` labels an
element's FIRST passage as its title line only when its text equals the prepared
packet's recorded heading, ignoring letter case, whitespace and punctuation; pairs
carry this as optional `heading_passage_ids`. Saved pair files without the field
take it from the manifest entry's `origin_run/01_inputs/packet.json` (recorded
under `input_files.heading_packet`), and only when that packet holds the same
passage text. On the 100 test packets the label finds 386 of about 437 title-only
lines; ~51 differ slightly from the recorded heading or span two lines, and 28
titles share a passage with content.

Jev v10 judges EVERY passage the translator received, title lines included: the
translator gets them as ordinary passages, and a3 turned 331 of 357 into statements
("X merupakan unsur") although its prompt says not to assert organizational
headings. The label only marks results: each source assessment carries
`heading: true|false`, the judgment lists `heading_passage_ids`, and unit summaries
add `source_excluding_headings`, so completeness is reported with and without title
lines. (v7-v9 sent the title as `element.heading`, asked nothing about it and listed
it under `excluded_source_units`.) The LLM judge strips the field and keeps its
exact prompt bytes and heading handling.

Jev v9 (QUESTION_VERSION 9, validation jev_choices_v3) is v7's text with three
options, pass/partial/fail: the `uncertain` option and its rules bullet are gone
(v7 never chose it; mean P(uncertain) 0.5%, max 0.23, on the 60-section sample).
A mirrored v8 wording (same pass/partial text on both sides, explicit exceptions,
a "Choosing" section) was tried once on that sample under a rule fixed beforehand
and not kept: support sensitivity rose 0.36 -> 0.41 but completeness pass-vs-not
kappa fell 0.74 -> 0.69 (below the 0.74 bar). The template fingerprint now also
covers the task texts. v7/v8 results are not mixed with v9. Jev v10
(QUESTION_VERSION 10) = v9 text minus the "Heading" rules section, all passages
judged.

## Select a style

The backend is selected independently from the comparison method. Omitted
`evaluation.backend` defaults to `llm`, preserving existing configuration behavior.
The `llm` backend supports all three styles below; `jev` initially supports granular
only. Both receive exactly the same prepared source/reconstruction pair contract.

Add style inside the existing evaluation object; binary is the default:

```json
{
  "evaluation": {
    "method": "reconstruction",
    "style": "granular",
    "model": {
      "provider": "openrouter",
      "name": "anthropic/claude-haiku-5.5",
      "connection_config": "configs/connections/openrouter_anthropic.json",
      "generation_config": "configs/generation/openrouter_none_reasoning.json",
      "max_output_tokens": 32768,
      "request_timeout_seconds": 600
    }
  }
}
```

The model settings are independent of style. Changing style requires a fresh
experiment/protocol; do not pool its scores with another style or earlier rubric.

| Style | Model judgment | Reporting |
| --- | --- | --- |
| binary | Whole-element pass/fail/uncertain per dimension | Strict element verdicts and a strict case rollup |
| partial | Whole-element pass/partial/fail/uncertain per dimension | Categorical mixtures, not a numerical half |
| granular | One local verdict per original passage and reconstructed sentence | Unit counts/rates and code-derived element/case rollups |

All three receive the SAME passage/sentence inventories. Binary/partial do not
return local assessment arrays. Granular must assess every supplied unit once and
in order. One judge call per case, not per element, passage or sentence. The model
returns {"elements": [<element result>, ...]} in the supplied element order. Code
checks the full inventory and the required verdict/reason fields.

Granular element results contain only element_id, source_assessments and
candidate_assessments. Each assessment has exactly id, verdict and reason. Missing
meaning, unsupported content and unresolved interpretations are explained directly
in that unit's reason. Binary/partial results contain element_id, completeness,
support and reasons. No style returns a separate findings or uncertainties list.

Incompleteness starts from each source passage and searches all candidate sentences
in that element. Support starts from a candidate sentence and searches all original
passages in that element. No one-to-one alignment is required.

Partial means a demonstrated mixture of retained/missing or supported/unsupported
content. It is not uncertainty, low confidence or necessarily 50% of meaning. No
numeric partial weight is assigned. An unresolved interpretation remains uncertain.
Pass means no defect detected, not proof of exhaustive fidelity.

## Reconstruction alignment

Only the SR reaches reconstruction. Its reasoning blocks carry stable element_id
values copied from the SR sections. The model returns:

```json
{
  "blocks": [
    {
      "element_id": "a1_u2",
      "sentences": [
        "Rama membawa kamera.",
        "Saksi Rani menyatakan bahwa Rama belum sempat menjual kamera."
      ]
    }
  ]
}
```

Code checks exact element IDs and order and assigns sentence IDs r0001, r0002, etc.
It saves 05_final/reconstruction.json and readable 05_final/reconstruction.txt.
The text has no technical headings or IDs. Sentence boundaries are model-supplied:
shape/ownership checks do not prove linguistic segmentation or faithfulness.

The source mapping (evaluation/units.py) reuses inputs/prepared.py and the packet's fixed
passage membership. Shared reasoning outside element blocks remains a SEPARATE
shared block; it is never injected into every element's judge context.

Packet/SR section IDs must match before an integrated reconstruction/judge call.
Do not infer alignment from headings, blank lines or similarity. Old plain
reconstructions remain historical evidence, but cannot silently become aligned
sentence lists. Reconstruct their saved SR into a fresh output, or explicitly
prepare an aligned pair file. Do not rerun translation to do that.

## Standalone evaluation of saved aligned pairs

The evaluate operation now consumes explicit pair_file entries. Earlier manifests
with source_file/candidate_file plain texts need explicit alignment; automatic
whole-case fallback is intentionally absent.

Manifest shape (configs/experiments/evaluation_pairs.example.json points to the
packaged fictional pair; replace it with real reviewed inputs for an experiment):

```json
{
  "entries": [
    {
      "evaluation_id": "case_001",
      "pair_file": "path/to/element_pairs.json",
      "origin_run": "optional original run identifier"
    }
  ]
}
```

Each pair file contains one or more element-scoped pairs:

```json
{
  "elements": [
    {
      "element_id": "a1_u2",
      "source_passages": [
        {"id": "p12", "text": "rama membawa kamera untuk diserahkan kepada rani"}
      ],
      "candidate_sentences": [
        {"id": "r0001", "text": "Rama membawa kamera dan menyerahkannya kepada Rani."}
      ]
    }
  ]
}
```

configs/experiments/element_pairs.example.json contains this fictional example.
Its sentence is deliberately imperfect calibration data, not a gold case answer.

Use the ordinary configured evaluate operation:

```json
{
  "format_version": 1,
  "operation": "evaluate",
  "purpose": "evaluation",
  "experiment_id": "new_element_judge_experiment",
  "manifest": "configs/experiments/evaluation_pairs.example.json",
  "evaluation": {
    "method": "reconstruction",
    "style": "binary",
    "model": {
      "provider": "openrouter",
      "name": "anthropic/claude-haiku-5.5",
      "connection_config": "configs/connections/openrouter_anthropic.json"
    }
  }
}
```

Choose actual input paths and an appropriate generation profile before an explicitly
authorized run. Credentials remain in the explicitly supplied ignored env file.
configs/experiments/evaluation_element_styles.example.json is the complete fictional
configuration. Change only evaluation.style to select partial or granular, and use
a fresh experiment_id for a different condition. It has not been executed.

## Integrated and saved-SR execution

Case/batch workflows use the same evaluator after successful reconstruction when
evaluation is configured. Translation-only execution still skips both stages.
Error-bearing translation candidates remain unreconstructed and unjudged.

operation reconstruct retains its separate-output behavior and optional target_run
continuation. A continuation still requires a terminal translation-only case and
refuses existing downstream artifacts; it is not a retry or migration of old judged
cases. Original packets/SRs/translation evidence remain unchanged. The one document
call has its own recorded stage; element files are extracted reports, not calls.

## Jev through OpenRouter Decisions

Jev uses the Decisions API rather than chat completions:

```json
{
  "evaluation": {
    "method": "reconstruction",
    "backend": "jev",
    "style": "granular",
    "model": {
      "provider": "openrouter",
      "name": "typesafe/jev-1.14",
      "connection_config": "configs/connections/openrouter_jev.json",
      "request_timeout_seconds": 600
    }
  }
}
```

`jev/questions.py` creates a Choice for each existing source passage and candidate
sentence and sends ONE request per element. The state is `{rules, element}`: the
shared meaning rules and only that element's passages and sentences, so other
elements cannot act as support. Each question's `instructions` object holds its
task (completeness for a passage, support for a sentence), `target_id` and
`target_text`; its `criteria` are one-line option definitions. Each question is
written to be answerable from the state plus its own instructions (whether TypeSafe
lets questions see each other is not documented; the split check found no label
change beyond re-run noise), and requests above about 32,000
bytes run in a less accurate long-context mode, so per-element metadata records
`request_bytes` and `long_context_expected`. The editable rules and options live
in `evaluation/jev/prompt_templates/`. No additional decomposition is generated.
Each `elements/NNNN/` folder holds that element's request, response, metadata,
validation and judgment; cost is summed over the element requests.

Jev returns choices, full probability distributions and confidence. Code restores
unit ownership from question_mapping.json, validates complete answer coverage,
finite probabilities summing to one within rounding tolerance, allowed choices,
highest-probability selection and confidence bounds. Reasons are null because the
model cannot generate them. It does not use LLM's required-reason validator.
Confidence is recorded only: no threshold, numerical partial credit, automatic
relabeling or fallback judge. This does not establish semantic correctness.

`openrouter_jev.json` uses the same OPENROUTER_API_KEY environment reference, a
separate /api/alpha base URL, TypeSafe-only routing, a documented snapshot alias
and one attempt. Timeout/uncertain network termination is never automatically
resubmitted. Native responses and available usage survive interpretation failure.
The code has source inspection only; no live call, tests or compilation ran.

The prepared profile reuses the four completed reconstructions from the v0.6 pilot:

```powershell
python -B -X utf8 scripts/run_experiment.py --config configs/experiments/evaluation_jev_saved4_20261113.json --env-file .env.local
```

This command is for a future explicitly authorized run, not an executed result.
It makes four judge requests with 46, 165, 67 and 56 questions, respectively; no
translation or verbalization is repeated. The earlier marker-blocked case is
excluded without changing that retained run. Output will be under
`runs/development/jev_granular_saved4_20261113/`. A rerun needs a fresh experiment ID.

Reference interfaces: [OpenRouter Jev guide](https://openrouter.ai/docs/guides/community/jev),
[Decisions API](https://openrouter.ai/docs/api/api-reference/alphadecisions/submit-a-decisions-request),
[Choice semantics](https://docs.typesafe.ai/primitives/choice).

## LLM reasons and response validation

Each backend has a `prompt_templates/reconstruction_judge.md` containing the
full rubric and its output instructions.
Every unit record has its verdict and explanation together. For partial, the reason
identifies what is retained/supported and what is missing/unsupported. For uncertain,
it explains the unresolved interpretation. For pass, it briefly states what matches.
Unit IDs can be mentioned in reasons for inspection; there is no second evidence list.

Code checks JSON fields, allowed verdicts, nonempty reasons and the complete ordered
element/unit inventories. It no longer requires partial/fail/uncertain to be repeated
in separate findings/uncertainties or validates quotations against duplicated lists.
Pure organizational units can be not_applicable; a heading mixed with reasoning
cannot be excluded under the rubric, though code cannot verify that interpretation.

This rejects structural inconsistencies, not semantic misinterpretations
such as an explanation falsely claiming two phones became one. Calibration examples
and whole-element equivalence instructions address that failure, but reliability
must still be evaluated empirically. No semantic correction/reviewer call is added.

An explicit reference requiring another element remains unresolved here. The judge
must report uncertainty where interpretation requires excluded context, rather than
silently importing it or treating unresolved identity as a definite contradiction.

## Artifacts and aggregation

```text
case/
  03_reconstruction/
    input.json, system.txt, user.txt, request.json, response.txt, metadata.json
    output.json, validation.json, preservation.json
  04_evaluation/reconstruction/
    input.json                        all ordered element pairs in the ONE request
    system.txt, user.txt, prompt.txt
    request.json, response.txt, metadata.json, transport/
    validation.json                   fields, verdicts, reasons and ID inventories
    elements.json                     element status/counts
    judgment.json                     completed case rollup
    elements/0001/
      judgment.json                   code-extracted result; no separate call
    elements/0002/ ...
  05_final/
    representation.json              unchanged accepted SR
    reconstruction.json              element IDs and numbered sentence records
    reconstruction.txt               readable reasoning only
```

The one case call retains raw output even on failure. A malformed, truncated,
incomplete or reordered document response fails evaluation; code does not silently
accept a subset of element judgments. A semantic fail is still a completed assessment.
Batch stop_on_failure controls other cases. All calls/attempts, including failures,
contribute to usage. Uncertain request termination still stops continuation dispatch.

Batch reports:
- evaluation_records.json retains case rows and element results.
- evaluation_summary.json reports case/element verdict counts, execution coverage,
  granular unit counts and full-unit rates.
- evaluation_cases.csv is the case table.
- evaluation_elements.csv is the element table.

Case/element CSVs identify the backend. Protocol hashes prevent silently combining
backends or rubrics. Provider-reported fees are retained as reported_cost_usd with
cost_reporting_complete, and summarized under cost. Missing fees are not estimated;
retry costs without complete reporting remain marked incomplete. Raw usage and
timing metadata remain available even when evaluation validation fails.

For Jev, the same evaluation directory additionally contains questions.json,
question_mapping.json, rubric.txt and native response.json, plus transport attempts.
The normalized per-element judgments contain null reasons and returned probability/
confidence fields. There are no system/user chat prompts for this backend.

For binary case rollup, any failed element fails that direction; otherwise uncertainty
prevents pass. For partial/granular rollup, all pass -> pass, all fail -> fail, a known
mixture -> partial, and unresolved assessments -> uncertain. The combined two-direction
diagnostic gives precedence to fail, then uncertain, then partial, then pass.

Granular not_applicable units are excluded from the substantive-unit denominator;
uncertain units remain in it and are reported separately. Failed/pending elements'
planned unit counts stay visible. Partial has no numeric credit. Source-passage
and candidate-sentence rates are separate; they are not percentages of semantic
information and should not be directly compared as equivalent-sized units.
An empty or entirely organizational side has no substantive unit rate (null), not
100%. Its no-defect-detected direction can pass; an empty candidate against actual
source reasoning still fails completeness through the source assessments.

Case completion rates and conditional unit rates have different denominators.
Valid element reports already persisted remain inspectable if later artifact writing fails.
Never hide failed/not-run cases or claim that a full-unit rate proves equivalence.

Reaggregation reads retained records without calling a model:
```python
from pathlib import Path
from spo_legal.evaluation.aggregation import reaggregate_evaluation

reaggregate_evaluation(Path("runs/evaluation/your_experiment"))
```

## Research boundary

Hwanjun Song, Hang Su, Igor Shalyminov, Jason Cai and Saab Mansour (2024),
*FineSurE: Fine-grained Summarization Evaluation using LLMs*, ACL, pp. 906–922,
[paper](https://aclanthology.org/2024.acl-long.51/), motivates sentence checking and
local coverage alignment. Sewon Min et al. (2023), *FActScore: Fine-grained Atomic
Evaluation of Factual Precision in Long Form Text Generation*, EMNLP,
[paper](https://aclanthology.org/2023.emnlp-main.741/), motivates distinguishing mixed support
inside a sentence. This implementation does not reproduce either metric: source
passages replace summary key-fact selection, every explicit meaning remains relevant,
and no externally retrieved factual truth is used. The earlier v0.3 reports contain
false failures; historical findings stay unchanged. The v0.5 five-output pilot
had four judge-response rejections and one earlier unknown-marker rejection.
This simpler v0.6 response contract is unrun; it does not establish judge reliability.
