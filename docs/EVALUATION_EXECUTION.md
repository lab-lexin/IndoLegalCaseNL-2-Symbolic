# Run and inspect element-scoped reconstruction evaluation

## Current boundary

Every judge style compares ONE element at a time. Its entire source context is that
element's exact original passages, and its entire candidate context is that element's
reconstructed sentences. No other element, original full judgment, SR or external
knowledge is sent to that judge call.

Verbalizer v0.12 produces element-owned sentence lists in one source-free call.
Judge v0.4 supports binary, partial and granular styles. This increment has source
inspection only: no tests, compilation, fixture/prompt execution, model/server calls
or commits. These changes have not established evaluator reliability.

## Select a style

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
      "max_output_tokens": 16384,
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
in order. One judge call per element, not one call per line/sentence.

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

The source mapping reuses translation/shared/prepared.py and the packet's fixed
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
cases. Original packets/SRs/translation evidence remain unchanged. Each new element
call has its own recorded stage, so usage/failures cannot overwrite another element.

## Evidence and response validation

The shared rubric and style contract live in evaluation/prompt_templates/element_*.md.
Every finding has affects, source_ids, candidate_ids, source_evidence,
candidate_evidence and explanation. References must identify units inside this
element. Quotes must occur in the CITED units, not merely somewhere in the case.
Exact matching is preferred; NFC/case/whitespace-only matches remain audited.

Incompleteness findings need source anchors; unsupported-content findings need
candidate anchors. Every granular partial/fail needs a matching finding, uncertain
needs a matching uncertainty, and pass/not_applicable cannot contradict such entries.
The complete local ID lists are checked against input inventories. Pure organizational
units can be not_applicable; a heading mixed with reasoning cannot be excluded.

This rejects structural/anchoring inconsistencies, not semantic misinterpretations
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
    input.json                        all planned scoped pairs, for inspection
    elements.json                     completed/failed/not-run element status
    judgment.json                     completed case rollup
    elements/0001/
      input.json                      ONLY this element's pair
      system.txt, user.txt, prompt.txt
      request.json, response.txt, metadata.json, transport/
      validation.json, judgment.json
    elements/0002/ ...
  05_final/
    representation.json              unchanged accepted SR
    reconstruction.json              element IDs and numbered sentence records
    reconstruction.txt               readable reasoning only
```

Each element call retains raw output even on failure. A failed element stops later
elements in that case; their not_run entries remain visible. Batch stop_on_failure
still controls other cases. All completed calls/attempts, including failed elements,
contribute to usage. Uncertain request termination still stops continuation dispatch.

Batch reports:
- evaluation_records.json retains case rows and element results.
- evaluation_summary.json reports case/element verdict counts, execution coverage,
  granular unit counts and full-unit rates.
- evaluation_cases.csv is the case table.
- evaluation_elements.csv is the element table.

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

Earlier completed elements remain inspectable even if the case later fails.
Case completion rates and conditional unit rates therefore have different denominators.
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
false failures; historical findings stay unchanged. This revision is unrun.
