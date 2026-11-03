# Semantic evaluation design: judicial NL to SR

**Status:** Working high-level design, 3 November 2026. This document records the
current evaluation direction. It is not an executable prompt, implemented evaluator,
validated metric, or authorization for model calls. Discussion and later evidence
will refine the design.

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
| Completeness | Source | Does the candidate correctly preserve all explicit source meanings and stated relationships? | Missing or altered meaning |
| Support | Candidate | Does the source support every meaning expressed by the candidate, under the same qualifications? | Unsupported, conflicting, or altered meaning |

Completeness includes correctness of preservation, not merely the presence of
similar words. Support includes correct attachment and scope, not merely plausible
content. For example, keeping a place name but attaching it to the wrong event can
change meaning.

The dimensions remain separate. A candidate can preserve everything while adding an
unsupported location, or omit a stated reason while expressing only supported
content. One alteration can affect both dimensions; their error counts must not be
added as though they were independent mistakes.

### Proposed verdicts

| Verdict | Completeness | Support |
| --- | --- | --- |
| `pass` | No missing or altered explicit source meaning is identified after comparison. | No unsupported or conflicting candidate meaning is identified after comparison. |
| `fail` | At least one definite omission or alteration is identified. | At least one definite unsupported or conflicting meaning is identified. |
| `uncertain` | The evaluator cannot confidently establish completeness because of ambiguity or interpretation difficulty. | The evaluator cannot confidently establish support because of ambiguity or interpretation difficulty. |

A definite failure remains a failure even if another part is uncertain. A pass is
an automated assessment, not proof of equivalence. Uncertainty should be explained;
it is not an invented source fact or a transport/parsing failure.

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

The exact evaluation unit remains open: a prepared packet, a complete unsur
discussion, or another justified scope. A source line is not automatically a
complete sentence or independent meaning. Whatever unit is chosen must retain the
context needed for shared identities and cross-section references.

Source passages and permitted context must be distinguished. Context can resolve a
reference without becoming extra target content. Missing input context must not
silently become a translator error. Preserve unresolved ambiguity and literal
`_unk_` content; do not fill unknowns with guessed facts.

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

## 5. Findings and proposed response shape

| Finding type | Operational meaning |
| --- | --- |
| `missing` | An explicit source meaning has no corresponding expression in the candidate. |
| `altered` | A corresponding expression changes an argument, relation, attachment, attribution, qualification, or other meaning. |
| `unsupported` | The candidate expresses something the source does not establish. |
| `contradicted` | The candidate conflicts with an explicitly incompatible source meaning under matching scope. |

Unsupported does not necessarily mean false. An intention to sell does not establish
a completed sale, but does not by itself establish that no sale ever happened.
An explicit non-sale status at arrest can conflict with a candidate sale before
that same arrest.

Findings explain the verdicts; they are not an exhaustive list of all correctly
preserved meanings. A single discrepancy can explain failures in both dimensions.
The exact JSON schema, evidence addressing, and handling of uncertain findings
remain implementation decisions.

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
  "findings": [
    {
      "type": "missing",
      "source_evidence": "berdasarkan laporan saksi moh samsud",
      "candidate_evidence": null,
      "explanation": "The witness's report as the stated basis for arrest is omitted."
    },
    {
      "type": "unsupported",
      "source_evidence": null,
      "candidate_evidence": "di rumahnya",
      "explanation": "The selected source does not establish the arrest location."
    }
  ]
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

## 6. What the baseline can quantify

Candidate measures are completeness pass rate, support pass rate, and overall
equivalence pass rate. Overall equivalence requires both dimensions to pass;
a definite failure in either prevents overall acceptance.

These rates describe the fraction of evaluated inputs meeting the criterion. They
do **not** mean that a particular percentage of all semantic content was preserved
inside each input. A discrepancy list alone is not a denominator for that claim.

Report uncertain verdicts and technical evaluation failures separately. Judge
parsing failures are not semantic decisions; missing translator outputs cannot
silently disappear from the experiment denominator. Exact denominator policy,
aggregation over unsur/judgment, and confidence intervals remain open. Unevaluated
and failed inputs must remain visible alongside scored candidates.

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

## 9. Open decisions before implementation

The next discussion should turn this baseline into an exact protocol: evaluation
unit and permitted context, prompt and SR interpretation instructions, response and
evidence schema, uncertainty and failure policy, and aggregation. Model selection,
generation settings, evaluator/verbalizer qualification, held-out sampling, and
cost must then be specified before a final comparative experiment.

It remains open whether reconstruction is the main automated route with direct
audits, whether both run on all evaluation inputs, and whether finer scores are
worth their complexity. Any combination of approaches needs evidence; agreement
or averaging is not automatically more accurate.

This document adds no runtime evaluator, changes no translation/SR contract, and
records no new model-run results. The next implementation discussion should start
from the source/candidate/verdict flow above rather than reinstate a mandatory
per-example checklist workflow.
