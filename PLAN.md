# Research plan: faithful judicial-text translation

## Objective and research questions

Develop a general procedure for translating explicit Indonesian judicial reasoning into
an SPO representation that preserves its content, qualifications, and stated connections.
Use source-free verbalization to inspect what survives, alongside direct source-to-SPO
review. Exact wording and a unique graph are not required.

The working questions are:

1. How faithfully does the translation procedure preserve explicit content and connections
   across selected judicial reasoning passages?
2. Which general representation conventions express the required distinctions, and where
   does the representation remain limited?
3. How do translation quality and pipeline completion vary under the compared translator
   conditions, with a fixed input, representation, and review procedure?

These distinguish translation quality, representation adequacy, and execution reliability.
Reconstruction is useful evidence, but a fluent verbalizer can conceal missing graph content.

## Current scope and unit of work

Start with substantive theft reasoning in judgments citing the old KUHP provisions:
taking, ownership, and intention to possess unlawfully. Exclude the legal discussion of
`barangsiapa` for now while allowing minimal identity context if needed.

Select complete court reasoning by content. Preserve definitions, accounts, evidence,
assessments, stated grounds, and element conclusions. Different judgments combine or
separate elements differently; retain their original divisions. Review and reconstruct
distinct element discussions separately while allowing shared referent IDs.

Input selection remains a development choice. An element boundary can fall inside an
XML line, and judicial reasoning can appear under misleading document section tags.
Candidate extraction must inspect content across the document. Any cleaned input is a
separately versioned derivative with traceability to preserved source text.

## Research phases and checkpoints

| Phase | Work | Checkpoint |
| --- | --- | --- |
| 1: Frame scope and evidence | Fix the translation objective, inspect the paper and judicial sources | A bounded task and source-selection rationale |
| 2: Representation baseline | General SPO conventions, shared IDs, qualifications, stated connections, element-section organization | A provisional target described in [SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md) |
| 3: Translation development | Prepare inputs, implement section organization, improve a general prompt, run and inspect development cases | A versioned pipeline with concrete source/SPO/prose findings |
| 4: Frozen evaluation | Freeze the protocol and compare translators on fresh judgments | Results with denominators, review provenance, failures, and limits |

Phase 2 is ready to guide Phase 3. Return to it when reviewed outputs demonstrate a
limitation; do not add a new representation mechanism for every hypothetical sentence.

## Phase 3: the next iteration

Use all five existing development judgments. Their complete targeted substantive
discussions have been manually prepared in
[data/selection_manifest_substantive.json](data/selection_manifest_substantive.json).
Automated input discovery and cleanup belong to a later end-to-end system.

The development iteration should:

1. Retain each element section's heading and order, including boundaries inside one line.
2. Keep shared objects and organize statements by the section they represent. Section
   membership must remain distinct from AND/OR groups and stated grounds.
3. Make that organization available to a source-free verbalizer, producing separate
   paragraphs for separate element sections.
4. Apply the same general conventions and prompt mechanism to other development styles.
5. Save new outputs separately and inspect the source against the SPO before inspecting
   reconstruction. Identify whether errors originate in selection, translation,
   representation, or verbalization.

The initial baseline uses one joint translation call per judgment. The active core
has shared `objects` and ordered `sections`; each section has `id`, `heading`, `statements`,
and `groups`. Technical v0.2 support is now implemented, including validation, restricted
correction, verbalizer input, fixture rendering, and version metadata. The 2026-10-14
development batch used translator v0.6 and exposed missing or changed meaning.
Translator v0.7, correction v0.6 and verbalizer v0.5 now apply the clarified event/claim
conventions. Two fictional demonstrations teach those patterns without loading the
corrected case answers. The [2026-10-20 development review](runs/development/20261020-five-case-events-v07/review.md)
records four completed cases and one failed correction. Meaning errors remain in the
accepted outputs; detailed comparison conditions remain to be fixed.

Proceed item by item: discuss the concrete scope, obtain approval, implement and verify,
then recap. Technical support, initial prompt alignment, offline verification and the
first substantive development batch are complete. The current follow-up documents the
event/claim convention and supplies [corrected five-case examples](data/examples/reviewed_five_case_v02/review.md).
Prompt alignment, focused offline checks, and the 2026-10-20 run and source review are
complete. The next iteration must address observed omissions, wrong referents, correction
scope violations, and reconstruction filling gaps. Restricted-edit correction is a
proposal, not implemented behavior. Approval of an item does not authorize later items
or additional live model runs. Checks stay focused on the current changes.

Reuse the existing translator → validation → bounded reference correction → verbalizer
flow. Correction only repairs eligible reference errors under a preservation restriction;
it does not restore omitted source meaning. Record first-pass and corrected success separately.

## Included development material

| Case | Prepared substantive selection | Useful variation |
| --- | --- | --- |
| Bondowoso | Lines 214–243 | Taking, ownership, and the decision not to examine the subsequent element; reasoning appears under `riwayat_tuntutan` |
| Wonosari | Ad 2–4, lines 216–226 | Taking, ownership, and intention appear separately |
| Sukoharjo | Ad 2–4, lines 123–135 | Different actors for driving, selling, and receiving proceeds |
| Bale Bandung | Ad 2–3, line 113 from column 64 through line 116 | Taking and ownership combined; boundaries share XML lines |
| Sidoarjo | Ad 2, lines 238–241 | Taking, ownership and intention combined |

The [data documentation](data/README.md) describes local sources and packet verification.
These five cases are development material, not a benchmark. The manual Bondowoso core
is a researcher-authored historical draft, not an independently annotated target.

The [earlier five-case review](runs/development/20261008-five-case-baseline/review.md)
documents execution and meaning issues before multi-element section organization.
The 2026-10-14 substantive batch informed separate corrected development drafts. The
retained 2026-10-20 batch assesses the revised prompts on the same development cases.
The drafts have source-to-record mappings and unresolved interpretations; they are not
independent gold or active demonstrations. Original PDFs and independent semantic
judgments remain unverified.

## Phase 4: evaluation preparation

Use judgment-level splits, retaining all sections from a judgment in one split. Check
duplicates and keep held-out judgments out of prompt/vocabulary development and examples.

Freeze the representation version, section policy, prompts, demonstrations, correction
policy, models/settings, verbalizer, and review rubric before the comparison. Choose a
feasible test size and report both judgments and selected sections; a planning number
alone is not a sample-size justification.

Start with a working configured translator, then compare a stronger and smaller translator
under the same protocol. A fixed development-only few-shot condition can be an additional
comparison. Record requested/returned models, latency, usage, and failures.

Assess separately:

- Structural completion, including first-pass versus corrected validity.
- Direct meaning preservation: omissions, additions, references, qualifications, section
  assignments, and explicit reasoning links.
- Reconstruction fidelity relative to the accepted core and original source.
- Bounded representation operations or controlled edits, where semantics are defined.

Define reviewer involvement and adjudication before scoring. Model-assisted judgments
remain a separately reported evidence source. Held-out results are not used for tuning;
a subsequent representation/prompt revision starts a new development cycle.

The working automatic-evaluation direction is source-based LLM judging, with direct
source-to-SPO review supporting reconstruction-based assessment. Silver-reference
comparison remains an option. Neither the judge nor a held-out benchmark is implemented.
Silver training-data production and small-model fine-tuning are planned after pipeline
development; their generation, filtering, split, and training protocols are not frozen.

## Deferred work

Formal predicate opposition, executable legal rules, consistency/entailment checking,
and independent verdict prediction are separate possible extensions. The current
contribution is the translation procedure and an evidence-based account of what its
representation preserves and fails to preserve.
