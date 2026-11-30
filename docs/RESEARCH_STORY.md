# Faithful translation of Indonesian judicial reasoning into an SPO-based representation

Research design — updated 17 November 2026. The comparisons describe the proposed study;
final model configurations, dataset sizes, and the assessment protocol remain to be fixed.

The central question is whether the source's explicit meaning survives translation:
nothing omitted, altered, or added without support. Model, workflow, and SFT
comparisons investigate that preservation. Resource use and representation-side
illustrations provide supporting evidence.

## Motivation and translation problem

- **Neuro-symbolic approaches offer useful possibilities for legal systems.**
  Neural models interpret language, while symbolic components operate over explicit
  facts, rules, and constraints. With defined semantics, symbolic processing can
  support repeatable execution, inspectable derivations, and consistency checking.

  - Existing examples include LLM-to-logic encoding for insurance coverage and
    legal-text translation into executable graphs [Kant et al., 2025][kant];
    [Sójka and Kowalczyk, 2026][sojka].
  - **→ These architectures create a practical dependency: the symbolic component
    needs information expressed in a form it can operate on.**

- **The information needed by that component is initially expressed in legal text.**
  A symbolic engine operates on the facts, relationships, or constraints supplied
  to it. A judgment expresses information through natural-language descriptions,
  accounts, assessments, and conclusions.

  - **→ There is a gap between the available document and the encoded input needed
    for symbolic processing.** For a text-to-symbolic architecture, a translation
    component must bridge that gap.
  - The engine can execute the supplied representation according to its semantics;
    that execution alone cannot establish whether the representation correctly
    expresses the source text.

- **Bridging this gap requires interpreting meaning before encoding it.**
  The source does not normally arrive as an explicit list of independent facts
  ready to be copied into symbols. A passage can combine several meanings, and
  references or qualifications can connect information across sentences.

  - The translator must determine who or what is referred to, separate the meanings
    being expressed, and preserve how they are attached before constructing the SR.
  - An account that a defendant intended to sell an item includes the selling
    action, its intended status, and attribution to the person reporting it.
    Extracting only the defendant, action, and item would change the claim.
  - Contextual proposition extraction and coreference/decomposition pipelines
    address related construction problems [Cetto et al., 2018][graphene];
    [Anuyah et al., 2025][codekg].
  - **→ Translation is therefore a semantic construction task:** organizing the
    text's meanings into an explicit representation, with their connections intact.

- **The same interpretation and decomposition decisions create opportunities for
  meaning to change.** A translator can omit a qualification, merge different
  referents, attach a circumstance to the wrong event, or add a plausible relation
  absent from the source. The resulting structure may still be well formed.

  - **→ Producing an SR is insufficient unless the translation is faithful.**
    The target must preserve the selected source's explicit content and stated
    relationships without omission, alteration, or unsupported additions.
  - Preservation includes identity, attribution, intention, negation, completion,
    conditions, time, quantities, and stated grounds.
  - A court's stated conclusion belongs in the translation. Missing legal premises
    are not supplied to complete its reasoning; testimony's truth and the judgment's
    legal correctness remain separate questions.

- **→ This study focuses on the translation component of that larger architecture.**
  It develops and evaluates a procedure for representing selected Indonesian judicial
  reasoning faithfully. This establishes evidence about an early interface on which
  later symbolic applications could build.

  - Downstream use would still require the representation to be mapped to the
    chosen engine's semantics and task requirements. The present SR is an
    intermediate target whose construction and preservation are investigated here.
  - **→ The central research problem is preservation during NL → SR translation.**
    Selected models and workflows are ways to investigate that problem; their
    ability to preserve meaning is their effectiveness on this task.

## Representation and research setting

- **→ To investigate translation, the target must make those meanings and connections
  explicit.** A passage can express several interrelated meanings, so the target needs
  building blocks that can be combined into a larger description. This study uses
  subject–predicate–object (SPO) statements connected through shared referents.

  - Nugroho et al. provide a direct foundation: an object-and-relation representation
    for technical standards, together with LLM prompting to generate it from text.
    Their pipeline and direct code-generation approaches both use examples
    [Nugroho et al., 2025, sections 2.5–2.6][nugroho].
  - **→ This study adapts both their SPO construction principle and their
    text-to-representation setting to judicial reasoning.**

- **The preservation requirement then determines what must surround basic SPOs.**
  Expressing isolated relationships would leave attribution, event circumstances,
  and combinations disconnected. The target therefore includes conventions that
  keep them connected while retaining SPO as its basis.

  - Shared referents connect statements about the same entity or occurrence.
  - Event constructions attach participants and circumstances to an occurrence.
  - Claim references preserve attribution and relationships involving propositions.
  - Explicit combinations and qualifications retain larger meanings.
  - These extend the SPO basis, with precedents in n-ary relation patterns and
    contextual proposition extraction [Noy and Rector, 2006][nary];
    [Cetto et al., 2018][graphene].
  - **→ General construction conventions motivate reuse across varied passages.**
    Their generalization and downstream usefulness still require empirical evidence.

- **Representation-side assessment supports this translation objective.**
  A small set of source-grounded examples can examine whether explicit participants,
  qualifications, or stated grounds are accessible through the connected SPOs.
  This also checks whether relationships have been hidden inside long object labels.
  These illustrations clarify the target and its limitations; a separate demonstration
  of legal inference or broad downstream usefulness is outside the main investigation.

- **Existing Indonesian judicial graphs establish a relevant comparison.**
  Hairurahman et al. use predefined legal relations, entity-type mappings, and
  selected information to construct a graph for sentencing analysis. Their evaluation
  includes entity extraction and sentence-length prediction
  [Hairurahman et al., 2026, sections 3.3–3.4][hairurahman].
  - Here, predicates remain source-sensitive within fixed structural conventions;
    the objective is to preserve all explicit meaning in the selected passage.
  - **→ The research distinction concerns information coverage, relation constraints,
    and fidelity assessment.** Both approaches produce relational structures.
  - Extracting a useful set of legal features does not, by itself, establish whether
    the selected reasoning passage's complete explicit meaning has survived.
    **→ This study examines that preservation problem for its translation target.**

- **The study needs a bounded source population for examining this translation.**
  Indo-Law supplies 22,630 Indonesian criminal judgments as preprocessed XML with
  section annotations [Nuranti et al., 2022][nuranti].
  - **Theft** provides variation in actors, objects, descriptions, and reasoning
    while limiting variation in legal subject matter.
  - **Element reasoning within pertimbangan hukum** connects facts, assessments,
    and element conclusions, making it relevant to the preservation problem.
  - Selection follows content rather than XML tags alone. Complete selected
    discussions retain their actual divisions, including combined elements.
  - **→ The resulting claims concern the tested population.** Transfer to other
    offences or sections requires further evidence; the dataset's geographic
    coverage, sampling, and text-processing history also bound generalization
    [Nuranti et al., 2022][nuranti].

## Investigating translation effectiveness with SLMs

- **Defining a suitable target leaves the problem of constructing it from text.**
  The translator still needs to interpret references, separate connected meanings,
  and encode them using the target conventions. LLM language processing and structured
  generation provide a candidate mechanism for performing these operations.

  - Nugroho et al. investigate LLM translation into a defined rule representation;
    CoDe-KG investigates coreference and decomposition before graph extraction
    [Nugroho et al., 2025][nugroho]; [Anuyah et al., 2025][codekg].
  - **→ These precedents motivate an LLM-based translation procedure for our task.**
    Whether it preserves the selected judicial meanings must be assessed here.

- **→ Organizing the procedure becomes a design choice worth investigating.**
  Because several interpretation and construction operations are involved, they
  can be requested together or exposed as separate stages.

  - **Direct translation** produces the final SR within one generation procedure.
  - **Staged translation** exposes intermediate decisions about referents and
    smaller meanings before constructing the final SR.
  - Staging may improve preservation or diagnosis, but can introduce additional
    errors and computation.
  - **→ Compare the workflows instead of assuming additional steps improve quality.**

- **→ Investigate whether selected SLMs can perform this translation faithfully.**
  This is a specified translation task with a defined target, making task-specific
  model evaluation and adaptation relevant. Research on specialized SLM use provides
  motivation for examining their capability [Belcak et al., 2025][belcak].

  - The central uncertainty is their effectiveness: which explicit meanings and
    relationships they preserve, omit, or alter under the translation procedures.
  - Selected untuned SLMs establish the initial capability baselines. Comparing
    models and workflows tests different ways to achieve the same fidelity objective.
  - Smaller parameter count alone establishes neither faithful translation nor
    an experimentally demonstrated efficiency advantage over a stronger LLM.

- **If smaller models need task-specific improvement, stronger-model outputs offer
  a possible source of supervision.** SynthKG provides a precedent for generating
  document–graph pairs through a multistep teacher and training a smaller direct
  generator [Choubey et al., 2026][synthkg].

  - **→ Investigate whether this transfer improves the smaller translator.**
    The proposed adaptation uses supervised fine-tuning (SFT) on selected
    teacher-generated silver NL–SR pairs: output-based distillation.
  - The student initially learns the original prepared text-to-final-SR mapping.
    Intermediate-stage training would require corresponding targets.
  - Teacher outputs remain candidate supervision whose quality must be assessed.
  - **→ Assess changes in faithfulness against the same untuned direct student.**
    Comparing the adapted direct student with an untuned staged condition can then
    show whether a single-call system retains or improves the observed effectiveness.
  - Calls, tokens, and latency can support that system comparison under declared
    conditions. It changes training and workflow together, so it does not isolate
    either effect. Upfront data-generation and training costs remain separate.

## Objective and research questions

- **Main objective:** develop a procedure for faithfully translating selected
  Indonesian judicial reasoning into an SPO-based representation, and investigate
  selected SLMs, workflow choices and silver-supervised adaptation against that target.
  Faithfulness means preserving explicit source meaning without omission, alteration
  or unsupported addition.

- **RQ1. How faithfully do selected SLMs translate the selected judicial reasoning
  into the defined SPO-based representation?**
  - Compare selected untuned models under a common direct-SR workflow. This
    characterizes the chosen models; it does not isolate model size or pretraining.

- **RQ2. How do different LM implementations of coreference resolution, division
  and relational unpacking affect final faithfulness and resource use?**
  - **RQ2a:** Which responsibilities should share an LM call? Compare joint
    labeled-tree generation with the proposed three-call C → D → U workflow
    and selected two-call variants, using the same compiler.
  - **RQ2b:** How does the scope of an unpacking call affect the final output?
    Compare global versus section-focused output using the same source background.
  - **RQ2c, candidate:** Does a bounded expansion pass improve unpacking?
    Compare single-pass trees with initial trees plus explicit expansion.
  - Workflow investigation is provisionally on Qwen 9B. Its conclusions are
    conditional on that model; select using development/validation evidence,
    never by silently tuning to final test outcomes.

- **RQ3. How does SFT on stronger-model silver representations affect a selected
  SLM's direct translation relative to its untuned direct baseline?**
  - Match the student, inference workflow and held-out inputs. Training and teacher
    provenance, target quality and checkpoint-selection policy remain explicit.

- All questions use the same final-output assessment. No independent coreference,
  division or unpacking accuracy metric is claimed. Intermediate artifacts support
  diagnosis; they are not verified intermediate labels.
- Direct SR is the overall baseline; compiled-direct is the closer reference for
  tree construction; current staged is the shared baseline for its modifications.
  Alternatives may perform worse. Existing teacher runs and prepared SFT targets
  remain immutable.
- See [the workflow experiment handover](WORKFLOW_EXPERIMENTS.md) for selectable
  configurations, call counts, checks, code ownership and pending protocol decisions.

## Methodology and experimental alignment

- **Specify the task before comparing implementations.**
  - Select complete eligible reasoning discussions and retain source links
    and section organization.
  - Define shared referents, SPOs, event/claim constructions, combinations, and
    interpretation rules through source-grounded examples.
  - **→ Freeze a common input scope and target for the comparisons.**

- **Develop the translation procedures against that target.**
  - Direct generation produces the final SR.
  - Coreference establishes shared referents and resolved text. Division
    identifies source-linked descriptions. Unpacking expresses relationships
    and supplies labels for new semantic nodes. Code compiles labeled trees
    into final SPOs and groups.
  - The LM can carry out those responsibilities jointly or pass explicit
    intermediate outputs between calls. The existing five-call staged workflow
    separately extracts entities within C and labels new nodes within U.
  - Detailed contracts and prompts are described in
    [the pipeline methodology](TRANSLATION_PIPELINE_REALIZATION.md).

- **Allocate the data according to its experimental role.**
  - Whole-judgment allocation keeps related elements and derivatives in the same split.
  - Development cases and prompt demonstrations remain outside the final
    experimental splits.
  - Training updates weights; validation supports selection; test judgments remain
    held out until final comparison.
  - **→ Generate and screen silver train/validation targets, then adapt the student.**
    Teacher and student procedures may differ, but every student target must be
    supported by its available input.
  - Teacher-generated test SRs are not required as reference labels.

- **→ Use matched comparisons to answer the RQs.**

  | Comparison | Conditions | Question answered |
  | --- | --- | --- |
  | Model capability | Selected untuned SLMs using the same direct workflow | RQ1: differences associated with model choice |
  | Workflow organization | Joint labeled trees versus separate C/D/U handoffs within one model | RQ2a: differences associated with grouping responsibilities into calls |
  | Generation granularity | Same staged preparation, global versus section-focused unpacking | RQ2b: output responsibility with source information matched |
  | Silver-supervised adaptation | The same selected student before and after SFT, both using direct inference | RQ3: change associated with adaptation |
  | Supporting system comparison | Fine-tuned direct student versus the same untuned model's staged condition | Whether direct generation retains or improves effectiveness with fewer calls or tokens; both training and workflow differ |
  | Optional stronger-model reference | A selected stronger LLM on the shared test inputs under its declared workflow | Additional capability context; assessed by the same procedure |

  - Comparisons use equivalent source information and the same target and
    assessment criteria. Generation budgets, examples, correction policies, and
    inference conditions are declared.
  - The direct baseline needs a documented prompting rationale and connection to
    existing text-to-representation approaches. Adapting an earlier method to this
    target is reported as an adaptation, not an exact reproduction.
  - Resource measurements support declared system comparisons; model size alone
    is not an efficiency result.
  - Model comparisons characterize the selected configurations; they do not
    independently isolate parameter count or training-data effects.

## Fidelity assessment and evaluator credibility

- **Claiming faithful translation requires a way to assess whether meaning survived.**
  The custom SR lacks validated reference representations, and different IDs or
  graph decompositions can express equivalent meaning.

  - **→ Exact agreement with one target is inadequate as the main semantic criterion.**
  - The proposed primary route reconstructs Indonesian text from the SR alone,
    then compares it with the original selected text.
  - **→ This asks what meaning can be recovered from the produced representation,**
    using the source as the reference rather than requiring one canonical graph.

        Source NL -> translation -> SR -> source-free verbalizer -> NL-hat
            |                                                        |
            +--------------- semantic comparison --------------------+

  - Herald provides a precedent for back-translation and semantic comparison,
    including analysis of evaluator errors [Gao et al., 2025][herald].

- **→ Assess both retained meaning and unsupported meaning.**
  - **Completeness:** does the reconstruction correctly retain every explicit
    source meaning and stated relationship?
  - **Support:** is every meaning expressed in the reconstruction supported by
    the source under the same qualifications?
  - Related work distinguishes completeness from faithfulness and evaluates
    legal outputs through information units [Song et al., 2024][finesure];
    [Enguehard et al., 2025][lemaj].
  - The LLM judge identifies discrepancies and returns decisions with evidence.
    The candidate policy uses pass/fail, with uncertainty recorded separately.

- **The reconstruction route introduces its own source of error.**
  A verbalizer may conceal a translation error or introduce a new one.
  - **→ Author review examines judge decisions and source–SR preservation**
    on selected examples.
  - Two authors independently rating shared examples permit an agreement estimate
    before adjudication. A single author reference supports judge–author agreement.
  - Cohen's kappa measures categorical agreement beyond chance, rather than
    correctness [Cohen, 1960][cohen]. Author involvement and limited review remain
    limitations of the evidence.
  - **→ Reconstruction is evidence about preservation, not proof of SR equivalence.**
    Limited source–SR inspection checks whether recoverable wording corresponds to
    meaningful graph relationships and helps diagnose verbalizer errors.

- **→ Establish evaluator credibility before interpreting final model comparisons.**
  - Develop and check the evaluator, then fix the verbalizer, judge, prompts,
    and criteria across conditions.
  - Direct automated source–SR judging remains a possible supporting assessment,
    with its own risk of graph misinterpretation. It is not a separate main RQ.
  - The protocol is described in [the evaluation design](EVALUATION_DESIGN.md).

## Results and interpretation

- **Each result answers a corresponding question.**
  - **RQ1 →** differences in faithfulness across models under a common workflow.
  - **RQ2a →** differences in faithfulness across call arrangements.
  - **RQ3 →** changes in direct translation faithfulness after SFT.
  - **RQ2b →** differences from section-focused unpacking with shared background.
  - Structural completion is reported separately, so semantic assessment does not
    silently exclude failed generations. Limited SR-side illustrations support
    interpretation rather than establish downstream reasoning performance.
  - Failures and uncertain judgments remain visible with explicit denominators.
    Paired comparisons and uncertainty estimates respect shared judgment inputs.

- **Resource use is supporting evidence with an explicit accounting boundary.**
  - Report latency, calls, tokens, and memory under declared hardware or service
    conditions, including reported attempts and failures.
  - Record teacher generation, training, and assessment costs separately.
  - **→ Distinguish lower recurring inference cost from lower total cost**
    across training and deployment.
  - A fine-tuned direct versus untuned staged comparison can reveal an effectiveness
    and inference-cost trade-off. It does not establish a general SLM-versus-LLM
    efficiency claim.

- **→ Explain what is preserved and where preservation fails through error analysis.**
  - Examine omissions, unsupported additions, identity and role changes,
    lost qualifications, and incorrect attachments.
  - Use intermediate artifacts to locate where an observed change first appears.
    Source–SR inspection helps distinguish translation, verbalization, and judge errors.
  - Interpret workflow and adaptation results within the limits of source coverage,
    silver-label quality, evaluator credibility, and resource conditions.

- **The contribution follows from the evidence obtained:** a specified target,
  an adapted translation methodology, and evidence about how faithfully selected
  models and workflows construct that target, including the effect of silver SFT.
  - Downstream legal inference and transfer beyond the tested scope require
    subsequent investigation.
  - The final protocol will specify article/mixed-charge inclusion, dataset sizes,
    model versions, comparison membership, generation allowances, silver acceptance,
    training configuration, and the evaluator-review sample.

## References

- Kant, M., Nabi, S., Kant, M., Scharrer, R., Ma, M., and Nabi, M. (2025).
  *Towards Robust Legal Reasoning: Harnessing Logical LLMs in Law*. [arXiv:2502.17638][kant].
- Sójka, S., and Kowalczyk, W. (2026). *Accurate Legal Reasoning at Scale:
  Neuro-Symbolic Offloading and Structural Auditability for Robust Legal Adjudication*.
  [arXiv:2605.02472][sojka].
- Nugroho, R., Krisnadhi, A., and Saptawijaya, A. (2025). *Large Language Model-Based
  Extraction of Logic Rules from Technical Standards for Automatic Compliance Checking*.
  Jurnal RESTI, 9(2), 343–356. [DOI: 10.29207/resti.v9i2.6285][nugroho].
- Noy, N., and Rector, A., editors (2006). *Defining N-ary Relations on the Semantic Web*.
  W3C Working Group Note. [Document][nary].
- Cetto, M., Niklaus, C., Freitas, A., and Handschuh, S. (2018). *Graphene:
  Semantically-Linked Propositions in Open Information Extraction*. [arXiv:1807.11276][graphene].
- Hairurahman, H., Perdana, A., Wijaya, D., and Arifin, S. (2026). *From unstructured
  text to structured reasoning: a hybrid knowledge graph for Indonesian sentencing
  analysis*. Artificial Intelligence and Law. [DOI: 10.1007/s10506-026-09507-8][hairurahman].
- Nuranti, E. Q., Yulianti, E., and Husin, H. S. (2022). *Predicting the Category and
  the Length of Punishment in Indonesian Courts Based on Previous Court Decision
  Documents*. Computers, 11(6), 88. [DOI: 10.3390/computers11060088][nuranti].
- Anuyah, S., et al. (2025). *Automated Knowledge Graph Construction using Large Language
  Models and Sentence Complexity Modelling*. EMNLP 2025, 15515–15539. [Paper][codekg].
- Belcak, P., et al. (2025; revised 2026). *Small Language Models are the Future of
  Agentic AI*. Position paper. [arXiv:2506.02153][belcak].
- Choubey, P. K., et al. (2026, v2; first submitted 2024). *Scaling Knowledge Graph
  Construction through Synthetic Data Generation and Distillation*. [arXiv:2410.16597v2][synthkg].
- Gao, G., et al. (2025). *Herald: A Natural Language Annotated Lean 4 Dataset*.
  ICLR 2025. [Paper and appendices][herald].
- Song, H., Su, H., Shalyminov, I., Cai, J., and Mansour, S. (2024). *FineSurE:
  Fine-grained Summarization Evaluation using LLMs*. ACL 2024, 906–922. [Paper][finesure].
- Enguehard, J., et al. (2025). *LeMAJ (Legal LLM-as-a-Judge): Bridging Legal Reasoning
  and LLM Evaluation*. NLLP 2025, 318–337. [Paper][lemaj].
- Cohen, J. (1960). *A Coefficient of Agreement for Nominal Scales*. Educational and
  Psychological Measurement, 20(1), 37–46. [DOI: 10.1177/001316446002000104][cohen].

[kant]: https://arxiv.org/abs/2502.17638
[sojka]: https://arxiv.org/abs/2605.02472
[nugroho]: https://jurnal.iaii.or.id/index.php/RESTI/article/view/6285
[nary]: https://www.w3.org/TR/swbp-n-aryRelations/
[graphene]: https://arxiv.org/abs/1807.11276
[hairurahman]: https://link.springer.com/article/10.1007/s10506-026-09507-8
[nuranti]: https://www.mdpi.com/2073-431X/11/6/88
[codekg]: https://aclanthology.org/2025.emnlp-main.783/
[belcak]: https://arxiv.org/abs/2506.02153
[synthkg]: https://arxiv.org/abs/2410.16597v2
[herald]: https://arxiv.org/html/2410.10878v2
[finesure]: https://aclanthology.org/2024.acl-long.51/
[lemaj]: https://aclanthology.org/2025.nllp-1.23/
[cohen]: https://doi.org/10.1177/001316446002000104
