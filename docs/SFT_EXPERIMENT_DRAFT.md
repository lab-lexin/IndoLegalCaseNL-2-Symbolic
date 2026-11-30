> **ROUGH DRAFT — research structure and implementation starting points.** This document
> records the direction discussed as of 31 October 2026. It is not a frozen protocol or
> an implemented training system. Settings, dataset sizes, acceptance thresholds,
> evaluation scores, costs, and file names remain provisional unless explicitly marked
> as agreed. Finalize them when packet preparation and translation development are ready.

# Silver-data SFT for judicial-text-to-SR translation

Implementation update, 15 November 2026: [SFT_IMPLEMENTATION.md](SFT_IMPLEMENTATION.md)
describes the separate `training/` package and Qwen3.5-9B configs. The initial
experiment now uses one fixed recipe and lowest-validation-loss checkpoint selection;
semantic reconstruction/judging assesses the selected output afterward. Earlier
4B, hyperparameter-search and semantic-shortlist suggestions below remain historical
draft alternatives. GPU compatibility and training quality have not been established.

## 1. Purpose and overall workflow

The aim is to train a small language model to translate selected explicit Indonesian
judicial reasoning into our symbolic representation (SR), preserving its content,
qualifications, participants, and stated connections. The task is faithful translation;
it does not require predicting verdicts or inventing legal premises.

The working experimental question is whether supervised fine-tuning (SFT) on
larger-model-generated silver examples improves a small model's translation compared
with its untuned checkpoint. This is a working question, not a finalized thesis RQ.

```text
Prepared, source-linked judicial-text packets
  -> allocate development / train / validation / test by judgment
  -> teacher translation for train and validation
  -> structural screening and the declared manual-review policy
  -> selected silver NL-SR pairs
  -> direct small-model SFT with LoRA
  -> validation and checkpoint selection
  -> held-out comparison using the shared inference/evaluation procedure
```

Related project documents are [the research plan](PLAN.md),
[the experiment system plan](EXPERIMENT_SYSTEM_PLAN.md),
[data preparation](DATA_PREPARATION.md),
[the SR conventions](SYMBOLIC_REPRESENTATION.md), and
[the direct/staged realization](TRANSLATION_PIPELINE_REALIZATION.md).

## 2. Agreed direction and open choices

| Area | Working decision | Status |
| --- | --- | --- |
| Training approach | SFT on selected silver NL-SR pairs | Agreed; RL is outside this initial experiment |
| Student task | Original prepared packet plus permitted context -> final SR, using the direct prompt | Agreed initial approach |
| Teacher procedure | Direct or staged translation can produce candidate final targets | Candidate selection and any mixing policy remain open |
| Weight updates | LoRA; full fine-tuning is outside the resource budget | Agreed |
| Base precision | Prefer BF16 LoRA; consider QLoRA only if needed | Working implementation direction |
| First machine | Start on DGX Spark GB10; move to cloud if measured runtime is impractical | Agreed sequence; no runtime estimate established |
| First model | Qwen3.5-4B as the implementation candidate | Provisional; final choice follows the untuned comparison |
| Training-target review | Reject broken structure; manually review a varied sample before scaling | Agreed direction; sample size and acceptance criteria remain open |
| Validation references | Manually review every included NL-SR pair | Agreed direction; review rubric remains open |
| Checkpoint selection | Frequent validation loss, then semantic assessment of a small shortlist | Draft; shortlist size, score and tie-breaking remain open |
| Augmentation | Explore after the real-source SFT baseline | Optional later experiment |

## 3. Teacher procedure versus student training task

The teacher may use multiple calls for reference resolution, decomposition, and graph
assembly. The student initially learns the final mapping in one call:

```text
Teacher: original packet -> direct or staged procedure -> final SR

Student input: direct instructions + original packet + permitted context
Student target: selected final SR
```

The teacher's generation prompt does not have to be identical to the student prompt.
The final target must nevertheless be a supported answer to the student's input.
Any source information needed to justify that target must be available to the student.
Do not train the student on resolved/decomposed text and then silently switch its
inference input to the original unresolved packet.

Reuse the versioned direct-prompt compiler and permitted packet projection for student
training and inference. The direct prompt can contain careful procedural guidance;
the initial response target is only the final SR, without separately supervised steps.

Retain the teacher's actual intermediate inputs/outputs where they were generated.
A direct-only call does not create observable stage outputs. Saved staged artifacts
could support later stage-specific training, but they would need their own assessed
input-target pairs. They are not automatically accepted intermediate labels.

For the initial dataset, select one target per input. If direct and staged procedures
produce competing candidates, record which was selected and why. Using several
alternatives or mixing teacher conditions is an explicit later design choice.

## 4. Data preparation, allocation, and silver quality

### Unit and split boundaries

Start with a coherent prepared packet containing the selected substantive reasoning
and its original section organization. Preserve the distinction between passages to
represent and context supplied only to interpret them. Finalize inclusion scope against
the current packet specification; historical development selections do not determine
the final scope automatically.

Assign whole judgments before silver generation. Keep every element, packet derivative,
duplicate source, and synthetic variant belonging to a judgment in the same split.
Development cases and prompt demonstrations stay outside the experimental splits.

| Collection | Purpose | Reference SR |
| --- | --- | --- |
| Development | Improve prompts, conventions, pipeline and review procedure | As needed for development |
| Train | Update student weights | Selected silver targets |
| Validation | Select settings/checkpoints and assess generated outputs | Fully manually reviewed targets for loss; source-based assessment as well |
| Test | Final comparison after experimental decisions are frozen | No silver target required for the proposed source-based evaluation |

The earlier preparation-check theft split contained 549 training, 69 validation and
69 test judgments. That temporary collection was removed on 9 November. The active
theft-only collection is `data/nl_packets/theft/v1/`, containing 2,208 mechanically
eligible candidates with content review pending. Its authorized 80/10/10 allocation
is saved at `splits/`: 1,766 train / 221 validation / 221 test, using seed 42. Packet
files live once under `packets/train/`, `packets/validation/` and `packets/test/`.
On 10 November, 100 active cases were selected from each held-out role. Use
`splits/validation_100.csv` for the active validation selection and `splits/test_100.csv`
for final test inputs. The remaining 121 in each role stay held out in remainder
folders. Full 221-case lists are retained; budget scenarios for the full pool below
are distinct from the active selection.
Historical counts below illustrate the training plan, not the current dataset allocation
or accepted training-pair counts.

### Target acceptance policy

Reject structurally invalid candidates before inclusion. Structural acceptance covers
the schema and implemented reference/group/cycle rules; it does not certify meaning.

Manually inspect a varied training sample before scaling, including different lengths,
reasoning styles, and constructions. Review the source against the SR for omissions,
unsupported additions, merged identities, argument roles, negation, intention versus
completion, timing, attribution, and explicitly stated grounds/conclusions.

The remaining structurally accepted training targets can be used as assumed answers
under that sampled evidence. Record them as individually unverified silver examples,
not gold. Report the sample selection, observed errors and exclusions; a satisfactory
sample does not prove correctness across the pool. Decide later whether to add batch
spot checks or additional targeted review.

Review every validation reference pair before using it for loss. Correct or exclude
unsuitable references with traceable decisions. A reviewed reference is an accepted
answer, not necessarily the only semantically valid SR.

An LLM judge or reconstruction round is not mandatory for training-target acceptance
under this draft policy. Reconstruction and judging remain planned evaluation tools.

## 5. Consistent targets and the SFT example

Before large-scale generation, tighten shared conventions for output structure, ID
assignment/reuse, section and statement ordering, predicate spelling/direction/reuse,
and the choice between direct SPO, events, claim references, and AND/OR groups.
Predicates remain dynamic: consistency must preserve source-specific distinctions.

Equivalent graphs can still have different decompositions or serializations. Use a
preferred convention to reduce arbitrary variation without claiming a unique correct
graph. Do not change meaning merely to obtain uniform targets.

The existing staged ID normalization in `spo_legal/representation/naming.py` operates
on structurally valid cores. It does not merge meanings or canonicalize predicates,
and does not establish universal direct/staged normalization. Any additional shared
normalization needs a separately defined, versioned policy.

One derived training example has this conversational structure:

```text
System: direct task instructions, schema and representation conventions
User: selected judicial text, separated permitted context and packet organization
Assistant: accepted complete final SR JSON
```

Use the selected checkpoint's chat template and supervise the SR response tokens only.
Source/instruction tokens and padding are not response targets. Teacher intermediates,
reviews, corrections, scores, and provenance stay outside the assistant target.

The loss is ordinary token-level SFT loss against the selected SR. No verbalizer or
judge call is required for each optimizer update, and no gradient passes through them.

Keep canonical NL packets and silver SR records as separate collections joined by
stable packet IDs. Formatted conversations are derived training artifacts. Record
source/target hashes, teacher provenance, split membership, and prompt/schema versions.
Preserve raw teacher outputs if a normalized training serialization is created.

## 6. Training implementation and first DGX pilot

### Implementation boundary

Keep training separate from `spo_legal` inference and serving. The proposed package
names below are a design sketch, not an available CLI:

```text
training/
  prepare.py       join packets/targets and format direct conversations
  profile.py       inspect complete lengths, masks and dataset integrity
  train.py         train, validate, save, resume and export adapters
configs/training/
  qwen35_4b_pilot.json
  qwen35_4b_sft.json
runs/training/<run_id>/
```

Reuse existing readers, schema validation and prompt utilities where appropriate.
Train in a dedicated Spark-compatible environment; do not modify the working serving
environment to install training dependencies. Unsloth, TRL and PEFT are the proposed
stack, using NVIDIA's Spark playbook as a starting reference. Verify and pin the actual
model/backend/dependency combination rather than copying old package versions blindly.

### Provisional starting configuration

| Setting | Starting candidate, to verify during implementation |
| --- | --- |
| Checkpoint | Existing pinned `Qwen/Qwen3.5-4B` revision from the serving profile |
| Precision/update method | BF16 frozen base plus LoRA |
| LoRA rank / alpha / dropout | 16 / 32 / 0 |
| Adapter placement | Supported language-model linear layers; exclude the vision branch; record resolved module names |
| Learning rate / optimizer | `1e-4` / AdamW |
| Microbatch / gradient accumulation | 1 / 8 on one device |
| Gradient checkpointing / packing | Enabled / disabled initially |
| Seed / full-run budget | 42 / up to 3 epochs |
| Loss | SR-response tokens only, with correct variable-length accumulation normalization |

LoRA is settled; these numerical settings are not. BF16 is the preferred starting
point. QLoRA adds quantization tradeoffs and is not assumed to be faster or equivalent
in quality. Unsloth's Qwen3.5 guidance advises against 4-bit training; recheck relevant
model/backend guidance during implementation if a quantized fallback is considered.

### Length and runtime gate

Profile the complete formatted example with the selected tokenizer: instructions,
source/context, target SR, and template tokens. Record the distribution and overflow
IDs. Source XML counts alone are not training-length measurements.

A 16,384-token ceiling is a pilot candidate for complete examples that fit. Do not
silently truncate targets or turn that pilot restriction into an unreported dataset
filter. If necessary, measure a larger ceiling, derive smaller coherent input-target
pairs, or document an explicit exclusion scope before freezing the experiment.

The proposed pilot uses 128 accepted training pairs spanning representative lengths,
30 optimizer updates, a reloadable checkpoint, and a few validation generations.
Separate compilation/warm-up from steady-state timing. Record peak memory, update time,
processed/supervised tokens, validation time, checkpoint time and generation time.
The pilot tests implementation and feasibility, not final translation quality.

For illustration, if all 1,766 training packets produce accepted pairs, effective
batch size 8 over 3 epochs implies about 663 optimizer updates, subject to the actual
batching policy. This replaces the earlier 549-example illustration. Estimate full runtime
from measured update times plus validation, saving and evaluation overhead. If Spark
is practical, continue there. Otherwise transfer the same versioned data/model/task
to a cloud GPU and remeasure a short run before committing to the full job.

## 7. Validation, checkpoint selection, and evaluation cost

### Separate frequent loss checks from expensive semantic assessment

Validation-reference review happens before training. Reviewing independently generated
student outputs is a separate job: low teacher-forced loss does not establish faithful
free generation, particularly when multiple valid SRs exist.

The latest working proposal supersedes the earlier epoch-only, loss-only selection
sketch: evaluate validation loss and save every 25 optimizer updates, then shortlist
two checkpoints for source-based semantic evaluation. Save/evaluate the final update
as well if it falls outside the interval. Treat the initial loss as a separate baseline.

The interval and shortlist size remain draft choices. The 30-update pilot primarily
checks runtime; it does not need to reproduce the full experiment's selection schedule.

During full training, loss checks use reviewed validation pairs and local forward
passes. They do not require independently generating SR, verbalizing, or calling an
external judge. They still consume GPU time. Retain resumable training checkpoints
with optimizer/scheduler/random state as supported by the selected stack.

For the shortlisted checkpoints, generate one SR per validation packet using a frozen
direct prompt and generation configuration. Assess raw translation before optional
correction; corrected pipeline performance would be a separate condition. Keep invalid
and incomplete outputs in denominators and report them separately from semantic scores.

The semantic evaluation path is:

```text
Original validation NL -> student SR -> source-free verbalized NL
Original NL + verbalized NL -> judge assessment
```

Define the semantic score, aggregation, structural-failure treatment and tie-breaking
before comparing outputs. Decide how direct source-to-SR human review validates the
judge and identifies verbalizer errors. Reconstruction similarity and judge agreement
do not certify that an SR is faithful. Final checkpoint selection by semantic score
remains a proposal until that evaluator and its budget are credible.

If only loss-based selection is feasible initially, declare that rule in advance and
report semantic results afterward; do not silently switch the selection criterion.
The final test set is not used to choose checkpoints, prompts or hyperparameters.

### Call and token budget

With the current 221 validation judgments, one SR per condition, one external verbalization call
and one external judge call per output:

| Conditions evaluated | Outputs | Verbalizer calls | Judge calls | Total API calls |
| --- | ---: | ---: | ---: | ---: |
| One checkpoint | 221 | 221 | 221 | 442 |
| Two shortlisted checkpoints | 442 | 442 | 442 | 884 |
| Two checkpoints plus untuned baseline | 663 | 663 | 663 | 1,326 |

These selection counts use one fixed direct prompt. The full final comparison now
budgets zero-shot and few-shot for all selected models/pipelines: 22 final conditions,
including both direct prompt styles for the one tuned student. Current staged v0.20
usage, independent verbalizer/judge choices, 221-versus-100 held-out scenarios and
price assumptions are detailed in [LLM_USAGE_BUDGET.md](LLM_USAGE_BUDGET.md).

These are planning counts, not executed usage. They exclude final test evaluation,
retries, chunking, repeat judging and additional conditions. Frequent loss checks do
not multiply these API counts. Freeze the policy for invalid SRs; never silently
omit failed outputs from quality reporting.

Price each call using the chosen provider/model's actual input/output rates:

```text
cost per evaluated output =
    verbalizer input tokens  * verbalizer input rate
  + reconstructed NL tokens * verbalizer output rate
  + judge input tokens      * judge input rate
  + judge response tokens   * judge output rate
```

Use matching rate units, normally per million tokens. Verbalizer input includes its
instructions and SR; judge input includes its rubric, original NL and reconstruction.
Measure representative requests/outputs before scaling. Include local generation or
cloud GPU time separately; API calls are not the whole evaluation cost.

Cache SR generations, reconstructions and assessments using input/output hashes,
checkpoint identity, prompt versions, model/provider settings and evaluator version.
Reuse matching artifacts instead of repeating paid calls. Handle any provider reasoning,
caching or batch-pricing rules explicitly when calculating the final budget.

## 8. Final comparison and optional augmentation

Freeze the checkpoint, input selection, SR conventions, prompts, generation settings,
correction policy, verbalizer, judge and rubric before the held-out test comparison.
Compare the untuned and SFT model on identical inputs. An untuned staged condition can
be retained as another pipeline comparison; direct final-SR SFT does not itself train
the stage-specific responses of that procedure.

Report structural validity/completion, source-faithfulness findings, reconstruction
assessment, judge validation evidence and resource cost separately. Record selection
and verbalizer failures so they are distinguishable from translator failures.

First establish the real-source silver-data SFT result. Later, separately investigate
multiple accepted SR targets for one input or controlled synthetic NL-SR pairs.
Renaming IDs or changing whitespace provides little meaningful coverage. More useful
variants might exercise wording, attribution, negation or intention, but their labels
still need assessment. Synthetic volume does not replace independent real judgments.

All variants inherit the originating judgment's split. Compare the original-data and
augmented-data conditions on the same untouched real test set, with training exposure
recorded so extra examples/updates are not mistaken for an isolated augmentation effect.

## 9. Checkpoints before implementation and execution

| Research checkpoint | Concrete deliverable |
| --- | --- |
| Translation and packets ready | Versioned packet scope, teacher procedure and shared SR conventions |
| Data allocation ready | Judgment-level memberships with development/duplicate exclusions |
| Silver data ready | Selected target records, manual sample findings, fully reviewed validation references |
| Training data ready | Reproducible formatted pairs, provenance, loss-mask inspection and length/overflow report |
| Spark feasibility established | Saved/reloaded pilot adapter, measured resource use and full-run projection |
| Evaluation protocol ready | Checkpoint-selection rule, semantic rubric/judge validation plan and cost estimate |
| Full experiment ready | Frozen configurations, reproducible training/export and held-out comparison |

Training code, silver selection/export, adapter serving integration and evaluation
implementation are still future work. Their names and interfaces above are proposals.
Writing this draft does not claim that these components or experiments have run.

## References and implementation starting points

- Choubey, Prafulla Kumar, et al. (2026). *Scaling Knowledge Graph Construction through
  Synthetic Data Generation and Distillation*. arXiv:2410.16597v2.
  [Paper](https://arxiv.org/abs/2410.16597). A multistep teacher-to-direct-student
  precedent; it does not validate our judicial representation or semantic evaluator.
- Dettmers, Tim; Pagnoni, Artidoro; Holtzman, Ari; and Zettlemoyer, Luke (2023).
  *QLoRA: Efficient Finetuning of Quantized LLMs*. arXiv:2305.14314.
  [Paper](https://arxiv.org/abs/2305.14314).
- Hugging Face. *TRL: SFT Trainer*.
  [Documentation](https://huggingface.co/docs/trl/sft_trainer).
- Hugging Face. *Transformers: Trainer*.
  [Documentation](https://huggingface.co/docs/transformers/main/main_classes/trainer).
- Hugging Face. *Accelerate: Performing gradient accumulation*.
  [Documentation](https://huggingface.co/docs/accelerate/usage_guides/gradient_accumulation).
- NVIDIA. *DGX Spark: Fine-Tune Faster with Unsloth*.
  [Playbook](https://build.nvidia.com/spark/unsloth/instructions).
- Unsloth. *Qwen3.5 Fine-tuning Guide*.
  [Documentation](https://unsloth.ai/docs/models/qwen3.5/fine-tune).

Software guidance and provider prices can change. Verify compatibility and freeze
actual versions at implementation time; this draft is not an installation recipe.
