# Research framing notes: faithful judicial-text translation

**Working discussion record — updated 17 November 2026.**

This document preserves the detailed reasoning behind the introduction, scope,
objectives, and candidate research questions. It is a reference for discussion and
later writing, not a finished introduction or a frozen experiment protocol. Proposed
comparisons and expected capabilities below are questions to investigate, not results.

The central theme is **faithful translation** of selected Indonesian judicial
reasoning into an SPO-based symbolic representation (SR): preserve its explicit
content and stated relationships without omission, alteration, or unsupported
addition. Selected SLMs, workflows, and silver-supervised SFT are the experimental
conditions used to investigate that objective. Representation-side assessment and
resource measurements are supporting evidence, not additional central objectives.

Discussion remains in conversation. [The research story](RESEARCH_STORY.md) presents
the connected narrative and a brief methodology/comparison map. Detailed protocol
choices remain to be finalized.

## 1. The argument to develop

    Neuro-symbolic legal systems offer useful downstream possibilities
        -> their symbolic components require suitable encoded information
        -> judgments express that information through complex natural-language passages
        -> reference interpretation and meaning decomposition are needed to encode it
        -> those transformations can omit, alter, or introduce meaning
        -> investigate faithful NL-to-SR translation
            -> specify an SPO-based target and preservation conventions
            -> assess how faithfully selected SLMs translate under direct/staged workflows
            -> investigate whether stronger-model silver SFT improves direct translation
        -> evaluate preservation against the source under a declared, bounded protocol

Faithfulness is the target property; effectiveness describes how well a selected
model/procedure achieves it. Structural completion, evaluator reliability, and
resource use remain separately reported outcomes. A smaller parameter count does
not establish faithful translation or a measured efficiency advantage.

Downstream reasoning motivates the work. The empirical focus is the translation
component. The target conventions make that component definable; they are not a claim
that this study has established a universal legal knowledge representation.

## 2. Motivation: a neural-to-symbolic bridge for legal applications

Neuro-symbolic legal systems can combine neural processing of natural language with
explicit facts, rules, constraints, or graph structures. Depending on the formalism,
the symbolic component can offer repeatable execution, inspectable derivations,
constraint checking, and explicit treatment of contradictions. These properties are
conditional on the encoded content and reasoning semantics; they do not establish
the correctness of the translation or of a legal conclusion by themselves.

Two relevant precedents illustrate the architecture:

- Kant et al. combine LLM-based encoding with logic programming for insurance
  coverage queries [Kant2025].
- Sójka and Kowalczyk translate legal text into a typed graph representation and
  execute it deterministically for contract-related adjudication [Sojka2026].

These studies support investigating the text-to-symbolic interface. They do not show
that any arbitrary SPO graph is already executable by their engines. Our translation
could provide an intermediate representation for subsequent work, but a downstream
system would still need a defined interpretation, legal-rule mapping, and appropriate
reasoning procedures.

Inconsistency checking is a possible future application. For example, opposing claims
would need aligned entities, occurrences, times, attribution, and a defined negation
semantics before a reasoner could treat them as a contradiction. A disagreement between
witnesses is not automatically a contradiction in the court's own accepted findings.

**Writing direction:** explain the potential of neuro-symbolic legal systems, expose
their dependence on correctly encoded information, and then introduce faithful
translation as the component investigated here.

## 3. What the translation preserves

The source is the selected prepared judicial text. The target changes its form while
aiming to preserve its explicit meaning. Semantic fidelity means no omitted, altered,
or unsupported meaning within that selected scope.

Preservation includes participants, identity, action or state, affected objects,
attribution, intention, completion, negation, time, conditions, quantities, and stated
connections or grounds. Definitions, accounts, assessments, and conclusions remain
distinct where the source distinguishes them.

For illustration, the invented passage:

> Saksi menyatakan bahwa terdakwa belum menjual barang tersebut.

must retain both the attribution to the witness and the non-completion of the sale.
Keeping the defendant, item, and selling action while losing those qualifications
changes the meaning. Similarly, a court's stated element conclusion belongs in the
translation, but an unstated legal bridge must not be invented to justify it.

Equivalent wording and alternative graph decompositions may be acceptable. Resolving
a supported reference changes an expression while preserving its referent. An
ambiguous or damaged expression should not be silently completed from legal or
commonsense expectations. Fidelity to a supplied text does not guarantee recovery of
information already lost during PDF extraction or earlier normalization.

The aspiration is complete preservation. Observed fidelity must be assessed and
reported; it cannot be guaranteed by the instructions given to the model.

## 4. Prior Indonesian judicial KG work: the specific distinction

Hairurahman et al. (2026), *From unstructured text to structured reasoning: a hybrid
knowledge graph for Indonesian sentencing analysis*, is directly relevant prior work
[Hairurahman2026]. It must be acknowledged rather than claiming that Indonesian
judicial graphs do not exist.

### What the paper actually describes

The following comparison is based on sections 3.2–3.4, particularly 3.3.1–3.3.2,
Table 2, and the discussion of semantic compression in section 4.1.2. In the inspected
PDF, the relation schema and assignment procedure appear on PDF pages 17–21.

- The study covers narcotics and corruption, drawing on Indo-Law and additional
  source material. Its pipeline combines rules for structured sections with
  relevance filtering and trained entity extraction for narrative text.
- The relation schema is designed with legal experts. Predetermined relation types
  include performs_action, subject_to_article, proven_by, quantified_as,
  classified_as, and known_as, alongside institutional relationships.
- Section 3.3.2 describes assigning these relations from entity types and text order.
  A criminal-action entity becomes a hub; type-to-relation mappings remain active
  until a subsequent criminal action or the end of the document.
- The paper explicitly prioritizes interpretability over expressiveness and uses
  entity–relation–entity triples rather than reification or n-ary constructs.
- Evaluation includes entity extraction and sentence-length prediction. Its graph
  intentionally compresses documents into selected core legal information.

These are reported properties of the method, not our endorsement of every doctrinal
interpretation or causal claim made in that paper. Predicate spelling and schema
presentation vary across its prose and tables; its high-level mapping approach is
clear, but exact reproduction would require inspecting implementation details too.

### How our task differs

| Aspect | Hairurahman et al. | This study's working target |
| --- | --- | --- |
| Main purpose | Extract legal information into a schema supporting sentencing analysis | Translate the selected text's explicit meaning into SR |
| Predicate vocabulary | Predetermined legal/institutional relation types and type-based mappings | Source-sensitive predicates within fixed structural and preservation conventions |
| Information selection | Retain task-relevant legal components through filtering/compression | Select the input scope first, then aim to preserve its explicit meanings |
| Representation | Entity–relation–entity graph with a designed domain schema | SPO basis with shared referents, event constructions, claim references, and combinations |
| Assessment | Extraction metrics and an extrinsic prediction task | Source-based fidelity assessment plus structural and resource outcomes |

The distinction is **schema-driven information extraction versus a source-faithful
translation objective**. Calling one output a KG and the other SR does not establish
that difference: our output is also graph-shaped and closely related to KG construction
and information extraction. The meaningful contrast is the target information,
predicate constraints, preservation requirements, and evaluation.

Our approach has a fixed output structure; it is not unconstrained generation. What
is not fixed in advance is an exhaustive offence-specific predicate inventory.
Source-sensitive predicate generation is a design choice, not evidence of greater
fidelity or a sufficient novelty claim by itself.

**Working gap:** the study investigates faithful translation of selected
Indonesian judicial reasoning into this SPO-based target, including the effects of
workflow, model choice, and silver-supervised adaptation. Avoid asserting that no
previous work has ever attempted a related representation. The literature comparison
must substantiate this more specific gap.

## 5. Dataset and scope choices

### Indo-Law

Indo-Law provides 22,630 Indonesian criminal judgment documents as preprocessed XML
with section annotations and source metadata [Nuranti2022; IndoLaw]. It is an existing
research resource from which source-linked reasoning inputs can be prepared.

The dataset paper describes first-instance decisions with permanent legal force from
five provinces and sampling influenced by punishment length. Consequently, the
collection is not a representative sample of all Indonesian criminal adjudication.
Use the dataset's scope and preparation history when interpreting results.

### Theft

Theft provides a bounded offence family in which descriptions, actors, items, ownership,
intention, evidence, and writing styles can vary across judgments. Holding the legal
subject matter relatively stable makes an initial model/workflow comparison manageable.

The local audit records 2,398 documents with the supplied category pencurian. This
supports data availability; it does not establish national crime prevalence or the
number of final eligible translation inputs. The evidence is the category-count field
in [the retained audit summary](../data_preparation/outputs/xml_audit/20261020-baseline-v1/summary.json).

Do not justify this choice by claiming theft is Indonesia's most frequent crime unless
that claim is separately established and relevant. Final inclusion must distinguish
the supplied offence label from the article or charge actually examined in the text.
The exact theft-article range and treatment of mixed charges remain to be finalized.

### Pertimbangan hukum and element reasoning

The dataset paper describes legal considerations as the judges' deliberations based
on legal facts [Nuranti2022, section 4.2.3]. This makes the reasoning a relevant setting
for investigating preservation of qualifications and relationships, rather than only
isolated names or fields. Legal argument-mining work also demonstrates that judicial
argumentation contains distinctions richer than generic premise/claim labels
[Habernal2024].

Call this a semantically demanding and task-relevant setting. Calling it the most
complex section requires a comparison not established here. Selecting it does not
prove generalization to other sections; that is a possible later experiment.

Select by content rather than trusting XML tags alone. Preserve complete examined
element discussions and their actual organization, including combined discussions.
Ad numbers are presentation positions, not universal semantic labels. The inclusion
policy should explicitly resolve element coverage, shared reasoning, and the boundary
between element conclusions and the overall final verdict.

### Input quality

Document observed normalization, sparse punctuation, unknown-token markers, and
section-boundary problems in the data/methodology description. Do not treat every
line as a complete sentence or infer missing content. These conditions characterize
the input; they need not become the central motivation of the introduction.

## 6. Why SPO, and how Nugroho connects to the study

SPO is selected as a small relational building block. Shared IDs let statements refer
to the same entity or occurrence, while combinations of statements express larger
descriptions. RDF supplies an established SPO graph precedent [RDF2014]. This does
not make our custom JSON representation RDF or give it RDF/OWL reasoning semantics.

The practical argument is compositionality: reuse general construction conventions
across varied source content rather than predefining every theft-specific relation.
This motivates investigating generalization; it does not demonstrate it. Atomicity
alone cannot establish universal expressiveness or downstream usefulness.

Nugroho, Krisnadhi, and Saptawijaya (2025) provide connections at several levels [Nugroho2025]:

| Foundation | Reported approach | Adaptation here |
| --- | --- | --- |
| Representation construction | Objects, relationships, atomic SPO statements, shared object links, and combinations in technical clauses | Compose judicial descriptions from SPOs while preserving references and qualifications |
| LLM translation | A defined representation is generated from text through prompting | Develop a judicial-text translator for an explicitly specified target |
| Workflow comparison | A pipeline method and direct code-generation method | Investigate staged and direct translation procedures in our setting |
| Downstream purpose | Execute logic rules against design facts for compliance checking | Study translation faithfulness and selected SLM effectiveness; downstream legal reasoning remains future work |

Section 2.5 develops the clause representation. Section 2.6 describes LLM prompting,
including reference resolution, clause analysis, and generation of logic rules. The
pipeline uses few-shot and chain-of-thought guidance, while direct code generation
also uses examples. Therefore, **pipeline versus direct** and **zero-shot versus
few-shot** are different experimental dimensions; do not describe its comparison
as though only the direct condition has examples.

The paper's setting differs: applicability and requirements are designed for technical
compliance. Judicial element reasoning offers a useful analogy because the court
discusses facts in relation to legal requirements, but it also includes interpretation,
attributed accounts, evidentiary assessment, and uncertainty. Our target represents
that written discussion; it does not automatically reproduce the court's decision.

We adapt both the SPO foundation and the text-to-representation research setting.
Additional event, claim, and contextual conventions respond to the richer meanings
in the selected judicial text. The paper's results motivate investigation rather
than predicting the outcome of our experiments.

## 7. Beyond isolated triples, while keeping SPO foundational

| Convention | Preservation role |
| --- | --- |
| Shared referents | Connect mentions only when supported identity is established |
| Event/activity referents | Attach participants and circumstances to the same local occurrence or intended action |
| Statement/content references | Express attribution and relationships involving claims |
| Combinations and qualifications | Retain explicit conjunctions, alternatives, intention, negation, conditions, and time |
| Element sections | Retain source organization without inventing support or conjunction |

The specification supports translation development. A limited representation-side
assessment can demonstrate how participants, qualifications, and stated grounds are
accessible through connected SPOs and identify relationships hidden inside labels.
This is supporting evidence about the target's use and interpretation; the study
does not require a separate downstream reasoning benchmark or broad expressiveness RQ.

An event object is an attachment point; its declaration alone does not assert that
the event occurred. A claim reference concerns proposition content rather than a
shortcut for appending arbitrary action details. Local source-supported event
identity is different from globally merging similarly worded actions.

N-ary relation patterns support representing a multi-participant situation through
an intermediate node [Nary2006]. Graphene preserves contextual connections between
propositions, while MinIE explicitly handles polarity, modality, attribution, and
quantities [Graphene2018; MinIE2017]. These are methodological precedents, not exact
implementations of our conventions.

Keep this justification proportionate to the translation focus. The target requires
clear interpretation instructions and representative examples. Claims of general
logical completeness or a superior representation would need additional evidence.
Future predicate canonicalization or reasoning layers may be useful, but should not
overwrite source distinctions to fit a downstream ontology during this initial task.

## 8. Neural translation and workflow: introduction-level treatment

LLMs provide candidate mechanisms for resolving references, decomposing complex
passages, and generating structured outputs. Nugroho supplies a direct precedent
for LLM text-to-representation generation; CoDe-KG and Graphene inform decomposition
and connection preservation [Nugroho2025; CoDeKG2025; Graphene2018].

For the introduction, state only that the study develops a staged procedure and a
direct alternative, then investigates how faithfully selected models translate.
Detailed handoffs, prompts, call counts, deterministic compilation, validation,
correction policy, and intermediate artifacts belong in methodology.

Use a selected strong teacher available by the declared study cutoff. Its capability
must be checked on development material; model size, reputation, or benchmark rank
does not establish correctness here. Avoid the claim that the strongest model as of
October 2026 is known or automatically produces faithful labels.

The evolving implementation is described in [the realization guide](TRANSLATION_PIPELINE_REALIZATION.md).
This framing record does not freeze its current number of stages or replace its contracts.

## 9. SLM effectiveness and silver-supervised adaptation

The empirical issue is how faithfully selected SLMs can perform this specified
translation task. Their effectiveness is characterized by preservation of source
meaning, with completion and failure outcomes reported separately. Comparing models
and workflows investigates different ways to achieve the same translation objective.

Research on specialized SLM use motivates examining their task-specific capability
[Belcak2025]. It does not establish that these models preserve our selected judicial
meanings. SynthKG supplies a close supervision precedent: a multistep teacher generates
document–graph pairs and a smaller model learns direct graph generation [SynthKG2026].

Our working adaptation is SFT on selected stronger-model-generated silver NL–SR
pairs. It can be called output-based or sequence-level distillation. This does not
require access to teacher probabilities, and it is not RL. Teacher errors remain
possible; screening does not turn generated targets into independent gold.

Final NL–SR pairs supervise direct final-SR generation. Training reference resolution
or another intermediate stage would require its own assessed input–target pairs.
The teacher's extra processing must not introduce target information unavailable
from the student's input.

Split whole judgments before silver generation and keep development examples outside
the final experimental splits. Train updates weights; validation selects settings
and checkpoints; held-out test judgments support final comparisons. Review training
targets under a declared policy and establish credible validation references. Test
evaluation need not use silver reference SRs.

Resource use is supporting evidence rather than the main rationale or RQ. It is
particularly relevant to whether an adapted direct student retains or improves the
effectiveness of an untuned staged system with fewer calls or tokens. That comparison
changes training and workflow together; it evaluates systems rather than isolating
either effect. The primary SFT comparison remains direct before versus after training.

Where resource comparisons are reported, state their accounting boundary:

- Translation latency, call counts, token use, and memory under declared conditions.
- All attempts and failures, with missing resource reports explicitly identified.
- Upfront teacher-generation and training costs separately from recurring inference.
- Evaluation/verbalization overhead separately from translation inference.

Do not infer a general SLM-versus-LLM efficiency advantage from parameter count or
API charges. Describe hardware/service conditions and any upfront costs before
claiming computational or operational savings.

See [the SFT draft](SFT_EXPERIMENT_DRAFT.md) for the separate training-design record.

## 10. Assessment when no validated reference SR is available

Different IDs, statement orderings, or decompositions can express the same meaning.
We currently lack independently validated reference SRs for this custom target.
Therefore, exact JSON/triple agreement with one generated target is insufficient
as the main semantic criterion.

The working reconstruction route is:

    Selected source NL -> generated SR -> source-free reconstructed NL-hat
              |                                 |
              +--------- semantic comparison ---+

The verbalizer receives the SR and its interpretation instructions, not the original
text or source sidecars that could restore missing meaning. The judge compares the
original selected source with the reconstruction.

Herald uses formal-to-NL back-translation followed by semantic comparison and
documents errors introduced by both stages [Herald2025, section 4.1.2 and appendix D.2].
This supports a practical assessment pattern, not a proof of equivalence. A verbalizer
can repair a bad SR or misstate a good one. Direct source–SR inspection on reviewed
examples helps distinguish these cases and checks that relationships are actually
expressed through the SR. Direct automated SR judging is a possible supporting
assessment, not a second main evaluation objective or prerequisite for every experiment.

| Dimension | Direction | Meaning |
| --- | --- | --- |
| Completeness | Source to candidate | All explicit source meanings and stated relationships are correctly preserved |
| Support | Candidate to source | Every expressed candidate meaning is supported under the same qualifications |

The dimensions are complementary. A candidate can omit meaning while making only
supported claims, or preserve source meaning while adding unsupported content.
An alteration can affect both dimensions; their findings must not be summed as
independent errors. FineSurE separates completeness and faithfulness in summarization,
and LeMAJ uses legal information units for evaluation [FineSurE2024; LeMAJ2025]. Our
criteria adapt these ideas to translation, where all selected explicit meaning matters.

The current early scoring direction is pass/fail per dimension with uncertainty
recorded separately. Sampling, qualification thresholds, and final aggregation policy
must be specified before interpreting the resulting rates as experiment evidence.
These produce dimension-level pass rates, not numerical precision/recall without
a defined counting scheme for information units. Both dimensions operationalize
faithfulness; their directional analogy to recall and precision does not change that.
The judge identifies relevant meanings and discrepancies; a manually authored
exhaustive checklist for every input is not required by this design.

See [the evaluation design](EVALUATION_DESIGN.md) for candidate forms and reporting.

## 11. Evaluator credibility and author review

Human review supplies comparison evidence about the evaluator. Define the rubric,
reviewer background, sample selection, and disagreement procedure before scoring.
Keep rubric development examples separate from examples used to check the finalized
evaluator. Examine omissions, unsupported additions, and uncertainty across conditions.

| Review arrangement | What may be reported |
| --- | --- |
| One author supplies decisions | Judge–author agreement and discrepancy analysis; no human inter-rater estimate |
| Two authors independently assess shared examples | Human–human agreement before adjudication, followed by judge comparison with the adjudicated decisions |

Cohen's kappa measures agreement for categorical ratings beyond chance [Cohen1960].
It is not an accuracy measure or proof that agreed judgments are correct. Report raw
agreement and disagreement patterns too, including judge false acceptance/rejection
relative to the human reference.

For verbalization, any agreement statistic concerns categorical decisions about
whether NL-hat faithfully expresses the SR. It is not calculated directly between
two differently worded prose reconstructions.

Review by the study's authors introduces potential dependence and confirmation bias.
Report it as author-reviewed evidence, not independent expert gold. Avoid showing the
judge's answer or translator identity before independent author ratings where feasible.
Controlled errors and equivalent-expression examples can supplement review, but do
not replace evidence on real outputs. Linguistic fidelity assessment also does not
establish the truth of testimony or the legal correctness of the court's reasoning.

## 12. Main objective, supporting work, and research questions

### Working main objective

Develop a procedure for faithfully translating selected Indonesian judicial reasoning
into an SPO-based symbolic representation, and evaluate its effectiveness with
selected SLMs on held-out theft-case reasoning.

### Why the supporting work is necessary

| Work | Role in the objective | Evidence or artifact |
| --- | --- | --- |
| Define representation conventions | Specify what a faithful output must express | Target specification and source-grounded examples |
| Develop translation workflows | Provide concrete ways to construct the target | Versioned direct/staged procedures and inspectable handoffs |
| Compare small models | Establish how faithfully selected models translate | Matched held-out outputs, semantic assessments, and failure records |
| Generate silver and adapt a student | Investigate changes in direct translation faithfulness | Assessed supervision, trained checkpoint, and matched untuned direct baseline |
| Establish assessment credibility | Make comparisons interpretable | Fixed protocol, author-review agreement, and documented limitations |

These roles are related but not identical. Defining the target and implementing the
workflow are methodological dependencies. Their existence is not an empirical answer
to whether a model translates faithfully. A small representation-side illustration
clarifies the target and its limitations, while resource measurements can describe
selected systems; neither becomes a separate principal RQ in this framing.

### Current RQ hierarchy and experiment mapping

Discussion checkpoint: 17 November 2026. Task scope remains the selected explicit
reasoning from held-out theft judgments under fixed representation conventions.
The three semantic responsibilities C/D/U are a foundation, not three required calls.

**RQ1:** How faithfully do selected SLMs translate that reasoning into the defined SR?
Use a common direct-SR condition across the selected models. Removing Qwen 4B is a
scope/cost decision, not evidence that all model sizes behave alike.

**RQ2:** How do different LM implementations of coreference resolution, division
and relational unpacking affect final faithfulness and resource use?

- **RQ2a** varies where C/D/U share a call. Compiled-direct is the existing joint
  labeled-tree condition. The three-call core would give each responsibility its
  own call, with labels returned during U. Two-call variants retain only the
  coreference handoff or the prepared-description handoff. These three alternatives
  are proposed. Existing staged and hybrid runs provide system comparisons.
- **RQ2b** varies how much each unpacking call returns. W2 outputs all sections
  together and W5 outputs one section at a time. Both keep the same resolved
  background and global preparation and labeling.
- **RQ2c, candidate** varies how a tree is built. Compare a complete unpacking
  response with an initial tree followed by bounded expansion. The expansion
  contract and implementation are pending.

The workflow study is provisionally on Qwen 9B. Holding the model fixed supports
within-model comparisons, not transfer claims about every SLM. Model selection
should use development/validation; selection based on final tests makes subsequent
optimization exploratory.

**RQ3:** How does stronger-model silver SFT affect a selected student's direct
translation relative to its own untuned direct baseline?
Match inference and held-out inputs; changing training and workflow together is a
supporting system comparison, not an isolated adaptation effect.

| Question | Necessary comparison | Interpretation |
| --- | --- | --- |
| RQ1 | Selected models, common workflow and inputs | Selected model configurations, not pure parameter-count effects |
| RQ2a | Joint versus separate C/D/U calls with the same model and compiler | Attribute differences to the tested arrangements, including the outputs passed between calls |
| RQ2b | Current staged versus section-focused unpacking | Change output responsibility first; retain background information |
| RQ3 | Same direct student before/after SFT | Record teacher/cohort/checkpoint provenance |

All conditions assess final SR outputs through the same fixed verbalizer/judge.
A reference-handling change can be assessed by its final effect without claiming
coreference accuracy. Intermediate inspection remains diagnostic; no separate
component metric is required in this study. Fidelity, structural completion,
assessment coverage and resource use remain distinct.

Direct SR is the overall baseline. Compiled-direct is the closer reference for
tree-based construction. Current staged is reused as the baseline for its
modifications. A justified alternative performing worse is still an informative
result. Development configuration membership is not a frozen final test plan.

Implementation and handover details are maintained in
[WORKFLOW_EXPERIMENTS.md](WORKFLOW_EXPERIMENTS.md). Progressive unpacking,
per-description processing, reference-presentation and inference-budget variations
remain candidates until selected and sufficiently specified.

### Subsidiary design questions are not automatically extra RQs

The project must decide how to express attribution, resolve mentions, or serialize
graphs. These are necessary design questions whose answers need explanation and
examples. A formal RQ should identify a principal uncertainty investigated with evidence.

It is acceptable for an RQ to assess a proposed method after the problem and method
are motivated. Naming a specific pipeline in the RQ is unnecessary if the intended
question concerns workflow organization generally. If staging is claimed to improve
quality, a comparison is needed. If staging only produces teacher candidates, it can
be a justified methodological choice without an independent workflow RQ.

## 13. Scope and protocol choices to finalize

| Topic | Current direction | Still to establish |
| --- | --- | --- |
| Contribution | Faithful translation methodology and evidence about selected SLM effectiveness | Final claim strength, novelty comparison, and release scope |
| Population | Selected Indo-Law theft reasoning under the provisions actually examined | Article range, mixed-charge handling, and final eligible counts |
| Text coverage | Complete selected element reasoning and its actual organization | Final inclusion policy, shared material, element coverage, overall-verdict boundary |
| Representation | SPO basis with preservation conventions; limited supporting SR-side assessment | Frozen target version and source-grounded illustrations of required distinctions |
| Models | Several declared small models; selected stronger teacher | Model/version choices, size range, teacher selection evidence, study cutoff |
| Workflows | Direct and staged procedures | Comparison membership, matched inputs, generation budgets, repair policy |
| Training | Silver-supervised direct final-SR SFT | Student selection, label acceptance, training size, checkpoint selection |
| Assessment | Completeness/support as faithfulness dimensions; reconstruction with limited source–SR inspection | Qualified evaluator, author-review sample, uncertainty and aggregation policy |
| Resource reporting | Supporting evidence for declared system comparisons | Hardware/service controls, inclusion of failed attempts, upfront-cost accounting |
| Generalization | General conventions and within-scope held-out evaluation | Evidence before claims about other offences, sections, or downstream tasks |

Avoid the unsupported claims that Indonesian judicial KGs do not exist, theft is
necessarily the most common national offence, legal considerations are proven the
hardest section, atomic SPO guarantees generalization, a strong teacher produces
correct labels, or reconstruction agreement proves SR equivalence.

The connected narrative, brief methodology, and RQ-to-comparison map are presented
in [the research story](RESEARCH_STORY.md). The next discussion can refine its
methodology and experiment configuration, including the result/discussion evidence
required for each RQ, before freezing the protocol.

## References

These are focused anchors, not a systematic or exhaustive literature review. Their
results motivate adaptations; none validates this particular representation or evaluator.

- **[Nugroho2025]** Nugroho, R., Krisnadhi, A., and Saptawijaya, A. (2025).
  *Large Language Model-Based Extraction of Logic Rules from Technical Standards for
  Automatic Compliance Checking*. Jurnal RESTI, 9(2), 343–356.
  [Publisher and DOI](https://jurnal.iaii.or.id/index.php/RESTI/article/view/6285).
- **[Hairurahman2026]** Hairurahman, H., Perdana, A., Wijaya, D., and Arifin, S. (2026).
  *From unstructured text to structured reasoning: a hybrid knowledge graph for
  Indonesian sentencing analysis*. Artificial Intelligence and Law.
  [DOI: 10.1007/s10506-026-09507-8](https://link.springer.com/article/10.1007/s10506-026-09507-8).
- **[Nuranti2022]** Nuranti, E. Q., Yulianti, E., and Husin, H. S. (2022).
  *Predicting the Category and the Length of Punishment in Indonesian Courts Based
  on Previous Court Decision Documents*. Computers, 11(6), 88.
  [DOI: 10.3390/computers11060088](https://www.mdpi.com/2073-431X/11/6/88).
- **[IndoLaw]** IR-NLP, Faculty of Computer Science, Universitas Indonesia.
  *Indo-Law: Indonesian law dataset containing section annotation of court decision
  documents*. [Dataset and documentation](https://github.com/ir-nlp-csui/indo-law).
- **[Habernal2024]** Habernal, I., et al. (2024). *Mining legal arguments in court
  decisions*. Artificial Intelligence and Law, 32, 557–594.
  [DOI: 10.1007/s10506-023-09361-y](https://doi.org/10.1007/s10506-023-09361-y).
- **[Kant2025]** Kant, M., Nabi, S., Kant, M., Scharrer, R., Ma, M., and Nabi, M. (2025).
  *Towards Robust Legal Reasoning: Harnessing Logical LLMs in Law*.
  [arXiv:2502.17638](https://arxiv.org/abs/2502.17638).
- **[Sojka2026]** Sójka, S., and Kowalczyk, W. (2026). *Accurate Legal Reasoning at
  Scale: Neuro-Symbolic Offloading and Structural Auditability for Robust Legal
  Adjudication*. [arXiv:2605.02472](https://arxiv.org/abs/2605.02472).
- **[RDF2014]** W3C (2014). *RDF 1.1 Concepts and Abstract Syntax*. W3C Recommendation.
  [Specification](https://www.w3.org/TR/rdf11-concepts/).
- **[Nary2006]** Noy, N., and Rector, A., editors (2006). *Defining N-ary Relations on
  the Semantic Web*. W3C Working Group Note.
  [Modelling patterns](https://www.w3.org/TR/swbp-n-aryRelations/).
- **[CoDeKG2025]** Anuyah, S., et al. (2025). *Automated Knowledge Graph Construction
  using Large Language Models and Sentence Complexity Modelling*. EMNLP 2025,
  15515–15539. [Paper](https://aclanthology.org/2025.emnlp-main.783/).
- **[Graphene2018]** Cetto, M., Niklaus, C., Freitas, A., and Handschuh, S. (2018).
  *Graphene: Semantically-Linked Propositions in Open Information Extraction*.
  [Full-method paper, arXiv:1807.11276](https://arxiv.org/abs/1807.11276).
- **[MinIE2017]** Gashteovski, K., Gemulla, R., and del Corro, L. (2017).
  *MinIE: Minimizing Facts in Open Information Extraction*. EMNLP 2017, 2630–2640.
  [Paper](https://aclanthology.org/D17-1278/).
- **[Belcak2025]** Belcak, P., et al. (2025; revised version 2026).
  *Small Language Models are the Future of Agentic AI*. Position paper.
  [arXiv:2506.02153](https://arxiv.org/abs/2506.02153).
- **[SynthKG2026]** Choubey, P. K., et al. (2026, v2; first submitted 2024).
  *Scaling Knowledge Graph Construction through Synthetic Data Generation and
  Distillation*. [arXiv:2410.16597v2](https://arxiv.org/abs/2410.16597v2).
- **[Herald2025]** Gao, G., et al. (2025). *Herald: A Natural Language Annotated Lean 4
  Dataset*. ICLR 2025. [Paper and appendices](https://arxiv.org/html/2410.10878v2).
- **[LeMAJ2025]** Enguehard, J., et al. (2025). *LeMAJ (Legal LLM-as-a-Judge): Bridging
  Legal Reasoning and LLM Evaluation*. NLLP 2025, 318–337.
  [Paper](https://aclanthology.org/2025.nllp-1.23/).
- **[FineSurE2024]** Song, H., Su, H., Shalyminov, I., Cai, J., and Mansour, S. (2024).
  *FineSurE: Fine-grained Summarization Evaluation using LLMs*. ACL 2024, 906–922.
  [Paper](https://aclanthology.org/2024.acl-long.51/).
- **[Cohen1960]** Cohen, J. (1960). *A Coefficient of Agreement for Nominal Scales*.
  Educational and Psychological Measurement, 20(1), 37–46.
  [DOI: 10.1177/001316446002000104](https://doi.org/10.1177/001316446002000104).
