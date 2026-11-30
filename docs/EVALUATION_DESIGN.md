# Semantic evaluation design: judicial NL to SR

## Current element-scoped implementation

Evaluation has independent llm and jev backends. Jev asks one Choice per source passage/candidate sentence,
in one OpenRouter Decisions call per element whose state holds only that element. It returns probabilities
and confidence without written reasons. Both use the same input boundaries and
deterministic rollups; neither uses confidence thresholds or automatic escalation.
See the execution guide for configuration.

The default LLM judge (prompt v0.9) supports binary, whole-element partial and granular passage/sentence
styles. ONE call receives the full selected reasoning/reconstruction organized by
element. ONE response returns all element judgments; evidence for an element must
come from its matching source/candidate units. Verbalizer v0.12 saves element-owned sentence records plus
readable prose. Contracts, verdict meanings and aggregation are described in
[EVALUATION_EXECUTION.md](EVALUATION_EXECUTION.md).

Both backends use a source completeness pass followed by a
reconstruction support pass. A partial verdict requires a retained or supported
assertion alongside a specific missing, changed, or unsupported assertion or
qualification. Shared names or topics alone do not establish a match. Partial
has no numeric weight, and unresolved interpretation is recorded as uncertainty.
Granular reports preserve counts of full, partial, failed, uncertain
and purely organizational units. Each granular unit has only id, verdict and reason.
Missing/unsupported meaning and uncertainty are explained there; no duplicate
findings/uncertainties lists are returned. Binary/partial keep dimension verdicts
and reasons only. Code checks structure, inventories and nonempty reasons, not
quotations or the semantic truth of explanations.
Source inspection only: no tests or model calls and no measured false-failure
reduction. Direct SR/conformance judging remains deferred.

The following sections retain the earlier whole-selection binary baseline and its
rationale. New runs use the current element-scoped contract linked above wherever
the earlier scope/response shape differs; historical reports remain unchanged.

**Previous baseline:** Reasoning-only reconstruction judge prompt v0.3, evidence validation v0.2,
verbalizer v0.11, 10 November 2026; the response JSON shape remains v0.1. Earlier live execution
completed both verbalizations, rejected one capitalization-mismatched quote, and
revealed both genuine errors and false-failure judgments. The current revision has
source inspection only, without tests, compilation or model execution. Direct SR
judging remains a draft.
No evaluator is qualified and no metric is validated by this increment.
The scoring baseline detects definite incompleteness and unsupported content, with
pass/fail decisions and uncertainty. A pass means no defect was detected in that
review, not proof of exhaustive completeness, full support or equivalence.

Current instructions require a whole-input search for equivalent meaning before
reporting a discrepancy. Paraphrases, explicit aliases, harmless repetition and
relationship restructuring are accepted; lost status, negation, attribution and
scope remain substantive. Fictional examples calibrate these distinctions.
The judge reference contains only selected original passages, joined verbatim without
an injected article/charge/element metadata block. Pure organizational headings,
numbering and technical metadata are outside the rubric. Inline text is not cut
with a regex: substantive legal references, definitions and conclusions remain in
scope even when next to a heading. Evidence must match exactly or under NFC/case/whitespace normalization;
normalized matches are audited and raw reports remain unchanged. This check does
not validate a finding's interpretation or retroactively qualify earlier judgments.

## 1. Objective and terminology

The translator should preserve the explicit meanings and stated relationships in
selected Indonesian judicial reasoning. Evaluation asks how faithfully the output
represents that text, including participants, identity, attribution, negation,
intention, conditions, time, quantities, and stated grounds or conclusions.

| Term | Meaning |
| --- | --- |
| NL | Original selected judicial text |
| SR | The generated SPO-based symbolic representation |
| NL-hat (NL̂) | Indonesian prose reconstructed from SR |
| Candidate | The SR or reconstruction being evaluated |
| Semantic fidelity | Preservation of explicit source meaning without omission, alteration, or unsupported additions |

The source is the reference for what was said. The evaluator does not decide whether
testimony is factually true, whether the court is legally correct, or whether an
unstated premise would make its reasoning valid. A stated conclusion belongs in the
translation; deriving a new conclusion is outside this evaluation.

Valid JSON and resolved graph references establish structural properties, not
semantic fidelity. Equivalent wording, IDs, or graph decompositions can express the
same meaning; exact text or triple matching is not the semantic criterion.

Representation conventions are described in
[SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md). The translation procedure is
documented in [TRANSLATION_PIPELINE_DESIGN.md](TRANSLATION_PIPELINE_DESIGN.md).

## 2. Two dimensions, applied to both candidate forms

| Dimension | Starting point | Question | Main failures |
| --- | --- | --- | --- |
| Incompleteness (`completeness` field) | Source | Is a specific explicit source meaning or relationship detectably missing or changed? | Evidenced omission or alteration |
| Unsupported content (`support` field) | Candidate | Is a specific candidate assertion unsupported under the source's participants, attribution and qualifications? | Evidenced unsupported, conflicting or stronger assertion |

Completeness includes correctness of preservation, not merely the presence of
similar words. Support includes correct attachment and scope, not merely plausible
content. For example, keeping a place name but attaching it to the wrong event can
change meaning.

The dimensions remain separate. A candidate can preserve everything while adding an
unsupported location, or omit a stated reason while expressing only supported
content. One alteration can affect both dimensions; their error counts must not be
added as though they were independent mistakes.

### Agreed early baseline: binary decisions per dimension

For each selected source/candidate pair, detect defects in the two directions separately
using pass/fail. Existing JSON keys are retained for compatibility. There is no
positive certification of complete preservation, and no partial-credit or model-estimated percentage score for
an individual input. `uncertain` is an explicit abstention when a relevant
interpretation cannot be resolved, not an intermediate quality grade.

| Verdict | Completeness | Support |
| --- | --- | --- |
| `pass` | No missing or altered explicit source meaning is identified after comparison. | No unsupported or conflicting candidate meaning is identified after comparison. |
| `fail` | At least one definite omission or alteration is identified. | At least one definite unsupported or conflicting meaning is identified. |
| `uncertain` | An unresolved interpretation prevents deciding whether an omission/alteration occurred. | An unresolved interpretation prevents deciding whether content is unsupported. |

A definite failure remains a failure even if another part is uncertain. A pass is
an automated assessment, not proof of equivalence. Uncertainty should be explained;
it is not an invented source fact or a transport/parsing failure.

This is a strict criterion: one definite omission or alteration fails completeness;
one definite unsupported or conflicting candidate meaning fails support. The judge
must inspect the whole comparison, rather than accepting an input after checking
only a few easy statements.

## 3. Two evaluation approaches

### A. Reconstruction-based evaluation: NL versus NL̂

```text
Original NL ------------------------------------┐
                                                v
Generated SR -> SR-only verbalizer -> NL̂ -> semantic judge
                                                |
                                                v
                               completeness / support / findings
```

The verbalizer receives the SR and its interpretation instructions, without the
original passage. Its responsibility is to express what the SR actually encodes,
including its mistakes. It must not restore omitted attribution or infer missing
participants from legal expectations.

The judge receives original NL and NL̂, without the SR. Evidence points to source
and reconstruction spans. This preserves the distinction from direct SR evaluation.

This approach was the initial evaluation direction and remains a candidate main
route. Whether it can be the sole automated route is unresolved. A mismatch can
arise from translation or verbalization; a match can conceal an SR error if the
verbalizer silently repairs it.

### B. Direct SR evaluation: NL versus SR

```text
Original NL ------------------------------------┐
                                                v
Generated SR + schema / deterministic context -> semantic judge
                                                |
                                                v
                               completeness / support / findings
```

The judge receives the actual SR, its modeling conventions, and the source. A
deterministic inspection view may expose object labels, referenced statements,
groups, sections, and dependencies while retaining their IDs. It must not introduce
an LLM paraphrase as an intermediate source of truth.

The judge examines connected meanings. It must not assume that an event object
establishes occurrence, that every referenced claim is unconditionally asserted,
or that section membership establishes logical support. Intention, attribution,
conditions, and AND/OR scope can depend on several connected records. Assertions
inside object labels also belong to the candidate and must not escape review.

Evidence points to SR IDs and their relevant connections. The main risk is the
judge misinterpreting the representation. Both approaches use the same dimensions
and selected material; their agreement alone does not establish correctness.

## 4. Baseline judge responsibility and information flow

The working baseline is **one judge call per selected source/candidate pair**.
The LLM itself identifies meanings, compares them, and reports discrepancies.
There is no prerequisite human-authored checklist or separately generated/frozen
per-example checklist. This keeps long judicial passages practical to evaluate.

```text
General task instructions + dimension definitions + output contract
                              |
Original selected NL + candidate + permitted interpretation context
                              |
                              v
                      One LLM judge call
                              |
                              v
                  Two verdicts + evidenced findings
                              |
                              v
                 Deterministic parsing and aggregation
```

The judge can inspect individual assertions within that call. This does not require
a separate annotation pipeline or a canonical gold SR for every input. Detailed
meaning-unit counts and partial-credit scores are deferred rather than assumed.

The agreed early unit is the complete selected reasoning in one prepared packet,
retaining article/unsur organization and shared references. Give one verdict per
dimension for that full input, with findings located in its content. A source line
is not automatically a complete sentence or independent meaning. Per-unsur scoring
and graph slicing are not prerequisites for the early baseline.

Source passages and permitted context must be distinguished. Context can resolve a
reference without becoming extra target content. Missing input context must not
silently become a translator error. Preserve unresolved ambiguity and literal
`_unk_` content; do not fill unknowns with guessed facts.

The initial compiler accepts only original `source_text` and reconstructed
`candidate_text`; no separate external context is injected. The caller supplies the
whole selected text and headings unchanged. Integrated execution joins original
target passage text in order, retaining source headings already within it. Any additional
interpretation-context policy belongs to later design. Do not evaluate
against translator-rewritten text or silently read the rest of a judgment.

### General instruction outline

The following describes responsibilities, not a finalized runtime prompt:

```text
Compare the candidate with the source for explicit meaning preservation.

Assess completeness from source to candidate.
Assess support from candidate to source.

Accept equivalent expressions and equivalent graph constructions.
Preserve attribution, negation, intention, conditions, and relationship scope.
Do not repair the candidate or infer unstated facts or legal premises.

Return pass, fail, or uncertain for each dimension.
Report discrepancies with exact evidence and a concise explanation.
```

## 5. Findings and response contract v0.1

The judge reports discrepancies without mandatory error-type categories. It does
not have to decide whether to label a discrepancy missing, altered, unsupported,
or contradictory before making a verdict. The evidence and explanation communicate
what happened; later analysis can optionally categorize those findings.

For example, intention does not establish completion, but also does not establish
that a sale never happened. Explain that difference instead of forcing a taxonomy.
Both dimensions failing does not imply one alteration: they can fail because of
independent omissions and additions.

Findings explain the verdicts; they are not an exhaustive list of all correctly
preserved meanings. A single discrepancy can explain failures in both dimensions.
Their number is not a denominator for measuring the proportion of meaning retained.
The response should associate each finding with its affected dimension or
dimensions, so a definite omission cannot coexist with a completeness pass. Code
can check that consistency and the evidence addresses; the LLM remains responsible
for the semantic interpretation.
The reconstruction template specifies five root fields: `completeness`, `support`,
`reasons`, `findings`, and `uncertainties`. `reasons` gives a brief justification for
each dimension, including passing decisions. Each finding/uncertainty has `affects`,
`source_evidence`, `candidate_evidence`, and `explanation`. Evidence fields are lists
of exact quotes from the respective input strings; use `[]` where an expression is
absent. A definite finding supports every failed dimension. An uncertainty entry
explains every abstaining dimension; local uncertainty may remain alongside a
definite failure elsewhere. No overall score, confidence percentage, or partial
credit is requested. Local response validation now checks these constraints and
quotation presence with audited NFC/case/whitespace tolerance; it does not verify
semantic interpretations. Fuzzy word, punctuation or numerical substitutions remain invalid.

### Worked reconstruction example

Source: PN Bondowoso 170/Pid.B/2012, p220, preserved in the
[saved development packet](../runs/development/v8t2a/cases/bondowoso_substantive/20261030T093111Z_e629e802/01_inputs/packet.json).
This is normalized XML text; the packet records that the original PDF was not
verified. Historical artifacts remain unchanged.

> bahwa terdakwa mengambil buah kelapa karena disuruh neneknya yaitu saksi karyati alias b niwati dengan maksud untuk dijual dan uang hasil penjualannya dipergunakan untuk membeli obat neneknya namun belum sempat dijual terdakwa telah ditangkap oleh pihak yang berwajib berdasarkan laporan saksi moh samsud berikut dengan barang bukti buah kelapa

The following candidate deliberately contains two discrepancies. It is an authored
illustration, not an observed verbalizer output or an executed judge result:

> Terdakwa mengambil buah kelapa karena disuruh neneknya, saksi Karyati alias B Niwati, dengan maksud menjual kelapa tersebut dan menggunakan hasil penjualannya untuk membeli obat neneknya. Sebelum kelapa sempat dijual, terdakwa ditangkap oleh pihak yang berwajib di rumahnya berikut barang bukti buah kelapa.

With the quoted source as the evidence boundary, the intended response is:

```json
{
  "completeness": "fail",
  "support": "fail",
  "reasons": {
    "completeness": "Dasar penangkapan berupa laporan saksi tidak dipertahankan.",
    "support": "Rekonstruksi menambahkan lokasi penangkapan yang tidak disebutkan."
  },
  "findings": [
    {
      "affects": ["completeness"],
      "source_evidence": ["berdasarkan laporan saksi moh samsud"],
      "candidate_evidence": [],
      "explanation": "Laporan saksi sebagai dasar penangkapan tidak dinyatakan dalam rekonstruksi."
    },
    {
      "affects": ["support"],
      "source_evidence": [],
      "candidate_evidence": ["di rumahnya"],
      "explanation": "Teks sumber yang dipilih tidak menetapkan lokasi penangkapan."
    }
  ],
  "uncertainties": []
}
```

The same example separates the dimensions:

| Candidate change | Completeness | Support |
| --- | --- | --- |
| Restore the report; remove the added arrest location | pass | pass |
| Omit the report; remove the added arrest location | fail | pass |
| Restore the report; retain the added arrest location | pass | fail |
| Omit the report; retain the added arrest location | fail | fail |

In direct SR evaluation, the judge would inspect the represented report/arrest
connection and any arrest-location statements, citing their actual IDs. Absence
must be assessed across relevant connected records, not inferred from one triple.

## 6. From binary verdicts to quantitative results

The quantitative measures aggregate no-defect-detected decisions: no incompleteness
detected, no unsupported content detected, and neither defect detected. These use
the existing completeness/support/overall pass fields. The combined pass requires
both dimensions to pass; a definite failure in either makes
the overall result fail. With no definite failure, unresolved uncertainty prevents
overall acceptance.

For illustration, suppose ten selected inputs all receive valid judge responses:

| Completeness | Support | Number of inputs |
| --- | --- | ---: |
| pass | pass | 5 |
| pass | fail | 1 |
| fail | pass | 3 |
| uncertain | uncertain | 1 |

The no-defect-detected rates over these ten hypothetical inputs are:

| Measure | Calculation | Result |
| --- | --- | ---: |
| No incompleteness detected | completeness passes / evaluated inputs = 6 / 10 | 60% |
| No unsupported content detected | support passes / evaluated inputs = 8 / 10 | 80% |
| Neither defect detected | both dimensions pass / evaluated inputs = 5 / 10 | 50% |
| Uncertain rate, for each dimension in this example | uncertain verdicts / evaluated inputs = 1 / 10 | 10% |

This table is hypothetical, not an experimental result. An uncertain item does not
count as a pass and remains distinguishable from a definite failure.

These rates describe the fraction of evaluated inputs for which no defect was
detected under the rubric, not the true fraction with fully preserved meaning. They
do **not** mean that a particular percentage of all semantic content was preserved
inside each input. Thus, "60% of inputs passed completeness" is justified by the
example; "60% of the source information survived" is not.

Report uncertain verdicts and technical evaluation failures separately. Judge
parsing failures are not semantic decisions; missing translator outputs cannot
silently disappear from experiment reports. The implementation reports semantic
pass rates over completed valid judgments, including uncertainty in that denominator,
and separately reports coverage and overall acceptance over all selected inputs.
Confidence intervals remain future work. Unevaluated and failed inputs stay visible
alongside scored candidates. See [EVALUATION_EXECUTION.md](EVALUATION_EXECUTION.md).

Strict binary scoring cannot distinguish a small omission from a major omission
through the verdict alone; findings provide that diagnosis. Longer inputs also
have more opportunities to fail. Compare systems on the same selected inputs and
scope, retain length/scope information, and qualify the evaluator before treating
its pass rates as reliable translation-quality estimates.

Structural completion, resource usage, and semantic verdicts provide different
evidence. Do not merge them into an unexplained composite quality score. If finer
partial-credit measures are later needed, their units and counting rules require
separate justification; the earlier exhaustive-checklist proposal is not the
current prerequisite.

## 7. Qualification, separate from routine evaluation

The LLM owns routine semantic judgment. Qualification asks how trustworthy that
judge is on a selected sample; it does not require manual checks for every input.

| Component | Evidence to develop |
| --- | --- |
| Direct SR judge | Whether it detects real errors and accepts equivalent valid graphs, including attribution and complex scope. |
| Verbalizer | Whether it expresses encoded content without omission, additions, or repair, including on deliberately flawed SRs. |
| Reconstruction judge | Whether it detects actual NL/NL̂ discrepancies while accepting equivalent phrasing. |

Possible qualification evidence includes independently reviewed examples, controlled
errors, valid alternative expressions, and inspection of disagreements. Reviewer
agreement, judge-human agreement, and translation quality are distinct quantities.
No sample size, qualification threshold, reviewer protocol, or repeated-call policy
is fixed here. Neither a powerful model nor a different model family guarantees
correct judgments.

## 8. Related research and adaptation boundaries

These papers motivate design choices; none validates this particular Indonesian
judicial representation or its evaluator.

### Main practical precedents

1. **Gao, G., et al. (2025). _Herald: A Natural Language Annotated Lean 4 Dataset_.
   ICLR 2025.** [Paper](https://arxiv.org/abs/2410.10878),
   [judge prompt](https://github.com/frenzymath/herald_translator/blob/main/worker/nl_inferencer.py),
   [evaluation orchestration](https://github.com/frenzymath/herald_translator/blob/main/run_backtrans_nli.py).
   Back-translates formal statements and compares original/reconstructed NL. Its
   judge explains differences and emits `||same||` or `||different||`. This motivates
   a direct comparison without a supplied per-example checklist. Our two verdicts
   and findings JSON are adaptations. Herald's multiple-candidate acceptance rule
   is not automatically our experiment policy, and its compiler is not applicable
   to our custom SR.

2. **Enguehard, J., et al. (2025). _LeMAJ (Legal LLM-as-a-Judge): Bridging Legal
   Reasoning and LLM Evaluation_. Proceedings of NLLP 2025, pp. 318–337.**
   [Paper and metadata](https://aclanthology.org/2025.nllp-1.23/).
   Section 3.2 describes an LLM decomposing a legal answer into information units
   and tagging them within the same prompt, including identifying missing content.
   This motivates in-call semantic inspection. Its QA relevance criterion and
   critical-omission selection are not identical to preserving all selected source
   content in a translation.

### Supporting methods

| Reference | Relevant contribution | Adaptation boundary |
| --- | --- | --- |
| Song, H., Su, H., Shalyminov, I., Cai, J., and Mansour, S. (2024). _FineSurE: Fine-grained Summarization Evaluation using LLMs_. ACL 2024, pp. 906–922. [Paper](https://aclanthology.org/2024.acl-long.51/), [prompt/scoring helpers](https://github.com/DISL-Lab/FineSurE-ACL24/blob/main/finesure/utils.py). | Separates factuality classification from key-fact alignment and derives scores from decisions. | Summary key-fact selection, sentence counting, and conciseness are not automatically translation metrics; its supplied-keyfact workflow is not required by our baseline. |
| Hu, X., et al. (2024). _Knowledge-Centric Hallucination Detection_. EMNLP 2024, pp. 6953–6975. [Paper](https://aclanthology.org/2024.emnlp-main.395/), [RefChecker code](https://github.com/amazon-science/RefChecker). | Claim-triplet checking distinguishes entailment, contradiction, and neutral outcomes. | Motivates support distinctions, but isolated triples can lose our claim attribution or event scope. |
| Huang, H., Chen, C., Sheng, Z., Li, Y., and Zhang, W. (2025). _Can LLMs be Good Graph Judge for Knowledge Graph Construction?_ EMNLP 2025, pp. 10929–10948. [Paper](https://aclanthology.org/2025.emnlp-main.554/), [code](https://github.com/hhy-huang/GraphJudge). | A trained judge assesses candidate triples and filters incorrect graph content. | This construction/filtering procedure does not itself supply source completeness evaluation or qualify a judge for our custom graph. |
| Lee, Y., et al. (2025). _CheckEval: A reliable LLM-as-a-Judge framework for evaluating text generation using checklists_. EMNLP 2025, pp. 15771–15798. [Paper](https://aclanthology.org/2025.emnlp-main.796/), [code](https://github.com/yukyunglee/CheckEval). | Uses decomposed binary questions instead of only broad subjective ratings. | Motivates explicit criteria, not a requirement for a separate exhaustive checklist for every judicial passage. |
| Chen, D., Wang, X., Ren, S., Ma, Q., Zhao, P., and Liu, A. (2026). _GBV-SQL: Guided Generation and SQL2Text Back-Translation Validation for Multi-Agent Text2SQL_. ACL 2026, pp. 18391–18406. [Paper](https://aclanthology.org/2026.acl-long.837/). | Uses SQL-to-text back-translation to assess alignment with an original question. | A reconstruction analogue; SQL semantics and its benchmark results do not establish fidelity for this SR or our verbalizer. |

## 9. Prompt mechanism now present

### Current scope and methodological justification

The verbalizer receives only SR-derived objects and ordered reasoning records,
without original NL, organizational headings or translator notes. It reads event
properties, statement/group scope and full substantive labels before writing prose.
The judge then compares that prose with the original reasoning, detecting evidenced
omissions and unsupported content. Neither model is asked to prove equivalence.

This adapts the omission/hallucination distinction in Dušek, Ondřej, and Zdeněk Kasner
(2020), *Evaluating Semantic Accuracy of Data-to-Text Generation with Natural Language
Inference*, INLG, pp. 131–137, [doi:10.18653/v1/2020.inlg-1.19](https://aclanthology.org/2020.inlg-1.19/).
That work checks both directions using NLI and template-based textualization. Our
custom SR verbalizer and LLM discrepancy detector are adaptations, not replications
of its metric or its accuracy results. No study cited here establishes reliability
for these Indonesian legal prompts; qualification against human judgments is pending.

Versions/hashes remain in saved run metadata for reproducibility, not reconstructed
prose. Historical headed reconstructions and judge findings remain untouched. A
new no-defect-detected rate must not be described as proven semantic accuracy or
silently pooled with earlier prompt protocols. Representation conformance remains
a supplementary research question, not a new criterion in the active judge.

| File under `spo_legal/evaluation/` | Responsibility |
| --- | --- |
| `llm/prompt_templates/reconstruction_judge.md` | Historical v0.3 rubric. |
| `llm/prompts.py` | Active `compile_reconstruction_judge(pairs=..., style=...)` composes the common/selected-style rubric with all ordered element inventories in one request and records their hashes. |
| `llm/prompt_templates/sr_judge.draft.md` | Deferred direct SR rubric, not selected by either backend. |
| `llm/schema.py`; `checks/evaluation/llm_judgment.py`, `llm_judgment_legacy.py` | Generative response schema; its validation and the historical parser. |
| `jev/questions.py`, `checks/evaluation/jev_answers.py`, `jev/backend.py` | Typed questions, native answer validation, recording and normalization. |
| `results.py` | Shared categorical rollups and unit counts. |
| `procedure.py` | One reusable recorded reconstruction-judge call and accepted judgment persistence. |
| `aggregation.py` | Pure counts/rates, JSON/CSV reports, and code-only reaggregation. |

This uses the same Markdown-resource and system/user separation as reconstruction
and translation. The compiler is provider-neutral and performs no model calls or
artifact writes. It imports no translator, packet projector, or model adapter.
The source must be a nonblank string; the candidate must be a string and may be
empty so a missing reconstruction cannot escape evaluation. Neither text is
stripped or rewritten. An empty candidate can pass support vacuously while failing
completeness; it cannot receive overall acceptance.

The payload contains only the two supplied text fields. The evaluation procedure
passes the compiled prompt to shared recorded calls with its own configured judge
runtime. Execution chooses standalone saved pairs or integrated evaluation after
reconstruction. A native response schema and local validator reject malformed or
inconsistent reports without semantic correction. The direct SR draft has no compiler
or execution route. [EVALUATION_EXECUTION.md](EVALUATION_EXECUTION.md) documents configuration,
input provenance, recording, failure policy and aggregation.
Only source inspection accompanied this increment: no tests, compilation, prompt
execution, fixture calls, or model runs were performed.

## 10. Qualification and remaining experiment decisions

Before a final comparative experiment, qualify the evaluator and verbalizer and
freeze source/candidate pairing, model/settings, held-out sampling and cost policy.
Explicitly authorize live verification of the source-inspected implementation.

It remains open whether reconstruction is the main automated route with direct
audits, whether both run on all evaluation inputs, and whether finer scores are
worth their complexity. Any combination of approaches needs evidence; agreement
or averaging is not automatically more accurate.

This increment adds evaluation execution, changes no translation/SR contract, and
records no new model-run results. The next implementation discussion should start
from the source/candidate/verdict flow above rather than reinstate a mandatory
per-example checklist workflow.
