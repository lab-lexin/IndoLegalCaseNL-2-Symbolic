# Indonesian judicial reasoning → SPO → reconstruction

This standalone research prototype investigates how faithfully a model can translate
explicit Indonesian judicial reasoning into a readable, reusable symbolic representation.
A separate model reconstructs Indonesian prose from the representation alone. Review
compares the source, representation, and reconstruction to identify lost or changed meaning.

The current verbalizer prompt is v0.7: reconstruct supplied wording and explicit
relationships without adding connections, completing missing content or repairing
the SR. Its five fictional examples illustrate these boundaries. Execution and SR
validation are unchanged. This revision has source inspection only; verbalization
and judge testing are deferred until the translation pipeline is ready. See the
[reconstruction prompt guide](docs/PROMPTING.md#source-free-reconstruction-and-section-alignment).

Run a configured experiment through `scripts/run_experiment.py`. Start any local model
server independently, then select its existing connection and generation profiles in
the experiment JSON. Gemini, hosted OpenRouter and Qwen examples live under `configs/experiments/`:

```powershell
python scripts/run_experiment.py --config configs/experiments/gemini_direct.example.json --env-file .env.local
```

This command makes model calls when executed. Edit the example's packet selection and
experiment ID first. Endpoint experiments support bounded case concurrency through
`execution.concurrency` (default 1); Gemini currently requires 1. Each case keeps its
stage order and uses the selected model for the procedure. The later authorized
[two-case Gemini check](runs/development/g2/review.md) completed the configured direct
route with two calls and first-pass structural acceptance. Endpoint/staged and other
operations were not exercised by that check. See the experiment plan's
[configuration and launcher](docs/EXPERIMENT_SYSTEM_PLAN.md#implemented-experiment-configuration-and-launcher)
section for fields, defaults and remaining work.

OpenRouter is selected with `model.provider: "openrouter"`. Put its key in the explicit
env file as `OPENROUTER_API_KEY`; never put a key in a connection or experiment JSON.
The prepared DeepSeek example is
`configs/experiments/staged_v011_deepseek41_two_theft.json`: model ID
`deepseek/deepseek-v4.1-flash-1017`, DeepInfra FP8 routing, high reasoning and a
65,536-token response allowance. Choose a fresh experiment ID before executing:

```powershell
python scripts/run_experiment.py --config configs/experiments/staged_v011_deepseek41_two_theft.json --env-file .env.local
```

The model belongs in the experiment JSON; upstream provider selection belongs in
`configs/connections/openrouter_deepinfra_fp8.json`; reasoning/sampling belongs in
`configs/generation/openrouter_high_reasoning.json`. Provider fallback is disabled,
requested parameters are required, and structural checks remain active. OpenRouter
currently uses one model across enabled stages and one case at a time. It streams
partial content, reasoning and safe diagnostics under each stage's `transport/`.

The retained translation development inputs focus on substantive theft elements under
the old KUHP: taking an item, ownership, and intention to possess unlawfully. Those
earlier inputs excluded `barangsiapa`. The current upstream sectionizer locates the
whole reasoning block, each examined article/charge and its complete element discussions,
including Ad 1. Reasoning stays in `passages`, routine setup becomes `context`, and an
`analyses` index records the hierarchy. The final overall conclusion stays outside the
selected block. Preserve each judgment's own divisions, including combined elements.

```text
Exact selected reasoning + marked context
                    ↓
              SPO translator
                    ↓
     shared objects / ordered reasoning sections
          (SPO statements / AND-OR groups)
                    ↓
       structural validation and bounded repair
                    ↓
         source-free Indonesian verbalization
                    ↓
          source / SPO / prose inspection
```

## Start with the research, then the implementation

Project-level guides live in `docs/`. Run their command examples from the project root.

| Document | What it explains |
| --- | --- |
| [Experiment system plan](docs/EXPERIMENT_SYSTEM_PLAN.md) | Overall architecture, agreed boundaries, implemented refactors, and remaining work |
| [PLAN.md](docs/PLAN.md) | Objectives, research phases, current evidence, and the next development iteration |
| [SFT experiment draft](docs/SFT_EXPERIMENT_DRAFT.md) | Rough silver-data/LoRA experiment structure, teacher/student boundaries, DGX pilot, validation and cost planning; implementation details remain provisional |
| [Evaluation design](docs/EVALUATION_DESIGN.md) | Completeness/support dimensions, direct SR and reconstruction judging, illustrative verdicts, related research, and open implementation decisions |
| [Evaluation execution](docs/EVALUATION_EXECUTION.md) | Standalone or post-reconstruction judging, independent model configuration, per-case records and aggregate results; source-inspected implementation, not yet run |
| [Data preparation](docs/DATA_PREPARATION.md) | Audit, Luna selection, packet export, proportional selection and stratified split/subset CSVs |
| [SYMBOLIC_REPRESENTATION.md](docs/SYMBOLIC_REPRESENTATION.md) | Phase 2 baseline, paper adaptation, general conventions, section organization, and open work |
| [TRANSLATION_PIPELINE_DESIGN.md](docs/TRANSLATION_PIPELINE_DESIGN.md) | Prepared-packet-to-SR procedure and the first single-call realization |
| [TRANSLATION_PIPELINE_REALIZATION.md](docs/TRANSLATION_PIPELINE_REALIZATION.md) | Direct/staged execution, concrete intermediate outputs, settings, and inspection paths |
| [PROMPTING.md](docs/PROMPTING.md) | Current translator/correction/verbalizer instructions and demonstrations |
| [CODEBASE.md](docs/CODEBASE.md) | How the code moves data through one run |
| [Model serving and endpoint inference](spo_legal/serving/README.md) | Qwen, Gemma and SEA-LION serving profiles, separate connection/generation settings, and the shared translation route; new model profiles have static verification only |
| [Archived small-model pilots](deprecated/small_lm/ARCHIVE.md) | Retired Kaggle/standalone workflows; active inference uses the shared runner and runtime assets live under `work/serving/` |
| [Codex Luna sectionizer](data_preparation/codex_luna_sectionizer/README.md) | Article/element selection, 250-case collection lists and resumable named batches |
| [Archived development material](deprecated/README.md) | Older finder, pilot outputs, manual packets and source-linked drafts |
| [runs/README.md](runs/README.md) | Retained evidence, artifact reading order, and output layout |
| [AGENTS.md](AGENTS.md) | Local rules for maintaining this project |

Technical readers support flat **v0.1** and section-based **v0.2**. The latter shares
objects while organizing statements/groups inside ordered sections. Validation,
reference repair, verbalizer input, and fixture rendering preserve that organization.
The active translator requests v0.2: its v0.10 instructions and two fixed synthetic
demonstrations use the same section-based contract. They guide shared referent and
predicate reuse while preserving each source's divisions. Input discovery and cleanup
are deferred; 15 substantive development inputs have been prepared manually. The baseline uses
one joint translation call per judgment.

The existing approach is now named `direct` and lives under `spo_legal/translation/direct/`.
`--translation-system direct` is the default for `translate`, `run`, and the batch runner.
Its v0.10 prompt handles shared referents/minimal mention substitution, connected
decomposition and SPO construction inside that one call. Only the final SR is returned;
no rewritten passages or decomposition trees are saved. The small v0.10 revision
prioritizes direct SPOs, keeps identifying descriptions in labels while decomposing
relationships, and clarifies argument roles and event/group construction. Its
[v0.10 five-case run](runs/development/20261026-direct-v010-five-case/review.md) accepted
four SRs structurally, rejected Bale Bandung's repair-created cycle and retained
serious meaning errors, particularly from correction. No test suite or reconstruction
was run. The preceding v0.9
[five-case development run](runs/development/20261026-direct-v09-five-case/review.md)
produced four structurally accepted SRs and an initial cycle rejection in Bale Bandung.
Source review found substantial meaning errors; no test suite or reconstruction was run.
Validation, bounded correction and reconstruction remain shared.
OpenRouter now uses up to three attempts for temporary technical failures, with
per-attempt evidence and usage accounting. Connection profiles can set
`"retry": {"max_attempts": 1}` to disable retries. Output-limit exhaustion is retained
as an incomplete response and is not automatically retried. See
[retry and token-budget behavior](docs/CODEBASE.md#technical-retries-and-output-budgets).
The [DeepInfra standard-route pilot](runs/development/v15t2di_none_r2/review.md)
used a 131,072-token allowance: Sukoharjo completed structurally, while Bondowoso
stopped during encoding with a local PermissionError. Retry recovery was not exercised.

The `staged` implementation is selectable. Its v0.18 flow makes five separate calls:
entity inventory -> reference resolution -> description division -> recursive unpacking
-> pending-object labels. Code compiles the accepted tree into SPOs/groups, then collects
the same v0.2 SR. Models receive selected
reasoning under prepared article/element headings, without an external CONTEXT block.
The initial entity dictionary can be incomplete. References uses its supported identities
and leaves uncertain expressions unchanged. Division identifies simpler activities,
states and relationships with exact source support. Unpacking returns compact id/edges
trees with optional notes, linked to unchanged division descriptions. It records new
names as pending declarations rather than requiring labels or per-child quotations.
The final model call returns only labels for the exact pending IDs. Code assigns record
IDs, writes every tree edge and AND/OR group, and declares explicit literal values.
Complex OR alternatives keep their properties bundled; content references reuse the
referenced unit's contents. Final unresolved references are rejected with an inspectable
candidate and precise errors. Entity dictionaries stay flat; identity grouping remains
deferred. Unpacking captures connector attachments while constructing each tree.
Content-level AND/OR can combine full node contents or reference another description;
participant-level AND/OR remains under its property. Each element's source and units
are displayed together. Division keeps manageable dependent continuations together;
unpacking can attach a connector across units using the same semantic IDs. Code does
not choose antecedents or infer missing connections. Eight fictional examples demonstrate
the stages. The [current I/O guide](docs/TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline)
explains each output and its owner.

The last stage keeps the name `translation_encoding` and directory `05_encoding`.
Its `output.json` is now the model's labels; `compiled.json` is the code-produced SPOs,
groups and record-to-tree paths. The authorized
[v0.18 two-case run](runs/development/v18t2di_none/review.md) completed Bondowoso and
Sukoharjo with first-pass structural acceptance: code compilation retained 388/97
edges and 45/9 conjunctions. The old empty selanjutnya endpoint is absent, but source
review finds incorrect actor roles, oversized predicates and lost money-use/purpose
structure. These are development candidates, not semantic acceptance. Ten calls used
144,488 reported tokens and USD 0.01929474960 in 275.016 seconds. No correction,
reconstruction, independent judge or separate automated test suite was run.
Configuration: `configs/experiments/staged_v018_deepinfra_none_two_theft.json`.

The preceding v0.17.1 kept scalar ID patterns and basic shape in the provider schema. Local checks
also enforce dictionary-key IDs, nonblank text, unique group members and connector
targets. DeepInfra rejected v0.17's propertyNames keyword before generation; schema
negation/uniqueness keywords also stay local rather than requiring provider support. Known
standalone connectors require a target in both unpacking and encoding. Property AND
groups may cover the connecting statements while nested details are checked separately.
The instructions are shorter; seven demonstrations retain the existing tree forms.
Contextual checks (source membership, references and preservation) remain local checks,
not claims of semantic correctness. The failed v0.17 attempt is retained under
runs/development/v17t2di_none. The compatibility rerun uses
`configs/experiments/staged_v0171_deepinfra_none_two_theft.json`.
The [v0.17.1 run review](runs/development/v17t2di_none_r2/review.md) records nine complete
calls without provider/storage errors. Bondowoso reached encoding but omitted two AND
groups; Sukoharjo stopped at selanjutnya -> null in unpacking. Neither produced an
accepted final SR. Source inspection also finds semantic errors beyond these checks.

`configs/experiments/staged_v016_deepinfra_none_two_theft.json` was run:
[v0.16 results](runs/development/v16t2di_none/review.md). Bondowoso stopped at an
invalid readable ID in unpacking; Sukoharjo stopped at a missing encoding AND group.
Nine calls completed without infrastructure errors; no final SR was accepted.
The v0.16 schema/prompt/examples update received source inspection only; no tests,
compilation, fixture/prompt execution or model calls accompanied it.

`configs/experiments/staged_v015_morph_none_two_theft.json` was attempted on 4 November.
The [v0.15 run review](runs/development/v15t2morph_none_r1/review.md) records Bondowoso's
three completed stages and Morph 502 interruption during unpacking; Sukoharjo was not run.
No tests or model calls accompanied this implementation. Task input snapshots now
omit accumulated runner state; division saves descriptions.json, and unpacking saves
its result in output.json with pending declarations in inspection.json.
The previous `configs/experiments/staged_v014_morph_none_two_theft.json` was used for the
[v0.14 non-reasoning pilot](runs/development/v14t2morph_none/review.md). Eight calls
completed through Morph. Both cases passed division but stopped at unpacking due to
missing object declarations. Division became finer (65/25 descriptions), while reference
resolution remained inconsistent. Neither reached encoding or final value declaration.
No correction or separate test suite accompanied that run. The previous
`configs/experiments/staged_v013_morph_none_two_theft.json` is the configuration for
the [authorized non-reasoning pilot](runs/development/v13t2morph_none/review.md).
Nine calls exercised all five stage types. Bondowoso failed unpacking order; Sukoharjo
reached assembly but had 23 undeclared references. Neither produced an accepted SR.
Both reference calls copied text unchanged despite passing structural checks.
The configuration uses versioned development inputs including
unsur 1. New runs organize `02_translation/` into `01_entities`, `02_references`,
`03_division`, `04_unpacking`, `05_encoding`, then code-only `06_assembly`.
The implementation initially had source inspection only. The later pilot ran the
normal model/validation path without a separate test suite or correction.
The earlier Morph pilot is configs/experiments/staged_v012_morph_rewrite_two_theft.json;
its settings and retained results describe the previous two-call method.
Gemini can use `configs/generation/gemini_high_thinking.json` through the experiment's
`model.generation_config`; omitted thinking settings retain provider defaults.
The first authorized
[staged run](runs/development/20261027-staged-v01-hard-three/review.md) attempted Bondowoso,
Bale Bandung and Sleman: all failed reference validation (overlap or nonexistent quote
occurrence), leaving decomposition/graph unrun. Additional source/meaning risks were
inspected. Three calls used 31,204 tokens; no fixes, reruns, tests or reconstruction.

In the historical three-call v0.2-v0.8 flow, downstream prompts omitted original text:
decomposition consumed resolved
passages/context plus referents, and graph construction consumes decomposition plus
referents. The original packet stays saved for inspection. Reference prompt v0.2 now
returns an object dictionary and complete passages with ref tags. Code strips only the
tags and requires exact source equality before rendering IDs, including attached -nya
spacing. There are no word numbers, character offsets or occurrence lists in that model
contract. The later [annotation run](runs/development/20261027-annot2/review.md) received
one response per case: nested tags, an added comma and a missing word stopped all three
at references. Its combined three calls used 28,597 tokens. Original path-length I/O
failures were preserved and the two uncalled cases recovered under a shorter path;
no paid response was repeated. No code/prompt fixes, correction or automated tests ran.
The earlier three-case edit-list run used v0.1 throughout.

Historical staged prompts v0.12 used source-free verbalizer v0.6. Reference resolution
accepts only entity referents and complete minimally rewritten passages. The model
handles entity substitutions and suffix spacing; code derives a source/output audit
without using string searches to place replacements. Faithfulness still needs review.
The prompt resolves inner entity references
before remaining mentions within one call. Event/claim text stays for decomposition. Readable
IDs such as membawa_tas remain unchanged. Decomposition returns nested source-linked
units containing statements/groups, plus new objects. Abstract-reference bindings
are no longer part of the response contract.
Code derives mappings and collects the records; nesting does not invent relationships.
The authorized [Morph/direct-rewrite pilot](runs/development/v12t2morph/review.md)
records v0.12 results and limitations. The preceding coordinate/high-thinking run is
retained at [v11t2h](runs/development/v11t2h/review.md). No separate automated tests or
fixture execution accompanied these runs. Historical runs retain their original versions. Units can span
consecutive lines using exact `source_fragments`; explicit SPO statements retain temporal
or other stated links independently of tree order. `_unk_` must remain literal through
references, decomposition, graph and verbalization. See the
[current contract and inspection files](docs/TRANSLATION_PIPELINE_REALIZATION.md#current-implementation-nested-spo-decomposition-v09).

The v0.4 scope increment in `translation/staged/scopes.py` reads prepared `analyses`
and displays fixed article/charge and element containers from the first call onward.
Code retains their membership after reference rendering and rejects decomposition
that changes sections or assigns a passage to another element. The dictionary remains
shared across the case. The [structured development manifest](data/development/staged/manifest.json)
contains copies of the five original theft inputs plus Sleman, with manually added
membership; archived packet text and historical runs are unchanged.

The earlier [v0.3 live run](runs/development/20261027-a3/review.md) completed Bale Bandung
structurally, rejected Bondowoso's source changes, and hit the output limit during
Sleman's decomposition. Source review found semantic errors in accepted output.
V0.4 raises the staged default ceiling to 24,576 tokens per call; `--max-output-tokens`
overrides it in single and batch runs. Direct and standalone verbalization retain their
8,192-token defaults. V0.4 has source inspection only, with no tests or model calls.

For example, to select staged translation when a run is explicitly desired:

```powershell
python -X utf8 -m spo_legal translate --provider gemini --packet data/development/staged/packets/bondowoso_substantive.json --translation-system staged --env-file .env.local --max-output-tokens 24576 --no-correction
```

Staged defaults to correction disabled. `--correction` enables the existing final-SR
reference repair; `--no-correction` disables it. `--reference-corrections 0|1|2` sets its
budget. Intermediate-stage failure always skips dependent stages; intermediate repair
is not implemented. Batches default to stopping on the first failed staged case;
`--no-stop-on-failure` continues to the next case. Direct retains its defaults of up to
two final-SR repairs and continuing the batch. Flags and effective budgets are recorded.
See the [realization guide](docs/TRANSLATION_PIPELINE_REALIZATION.md#current-staged-implementation)
for the exact handoffs and remaining limitations. Unknown systems fail before run creation.

Model execution goes through `spo_legal/models/`, independently of the translation
procedure. Installed backends are Gemini, compatible chat endpoints and OpenRouter.
Python callers can inject a `ModelRuntime` through `execute(model_runtime=...)`.
The original extraction received source inspection; subsequent run reviews distinguish
which providers and operations have actually been exercised.

`spo_legal/execution/` owns case/batch orchestration, recorded model calls, artifact
storage and usage aggregation. Start with `case.py` for one input, `calls.py` for model
requests and `recording.py`/`layout.py` for outputs. Correction and reconstruction now
own callable procedures alongside their prompts. `representation/schema.py` owns SR
parsing and structural checks. The package root contains only `__init__.py`,
`__main__.py`, `packets.py`, `errors.py` and `diagnostics.py`; old runner/helper
compatibility files have been removed after updating active callers.
Provider-specific code lives
under `models/adapters/`: Gemini owns its REST/retry/counter conversion, chat_endpoint
owns endpoint/vLLM serialization, and OpenRouter owns reasoning/routing configuration.
`models/chat_transport.py` supplies shared SSE/partial-output recording and token usage.
Direct, correction and reconstruction
components own their compilers/templates. `prompts/common.py` contains reusable
prompt structures and helpers; `models/transport.py` contains reusable HTTP error
classification. `scripts/run_batch.py` is a thin entry point to
`spo_legal/execution/batch.py`, whose `execute_batch()` API can also be called from Python.
The execution extraction received source inspection only; no tests or model calls ran.
Layout v3 and current options remain in use. The planned experiment configuration and
revised run organization are recorded in [the system plan](docs/EXPERIMENT_SYSTEM_PLAN.md).
The former root Gemini/network/prompt/correction modules were removed, with active
imports and bundle dependencies updated.

The subsequently authorized [five-case direct verification](runs/development/20261025-direct-refactor-five-case/verification.md)
exercised the refactored translation-only path: four valid final SRs and one Bondowoso
rejection for a cycle after correction. All eight model calls returned without transport
errors; normalized usage totaled 77,844 reported tokens. Initial request bodies matched
the prior v0.8 batch byte for byte for all five cases. This verifies the exercised
execution paths, not semantic fidelity or reconstruction. No broad test suite was run.

The original five theft inputs are joined by five more Pasal 362 inputs, one Pasal 363
input, and four non-theft inputs. All exclude the first element discussion; the traffic
case retains the remaining discussion from both examined charges. See the
[packet inventory](data/README.md#ten-additional-substantive-inputs) for exact selections.

The SR guide now clarifies how event objects connect an action's participants and
circumstances, while statement references describe claims and their stated grounds.
The corrected five-case examples illustrate that target. Translator v0.10, correction
v0.7 and verbalizer v0.5 now apply the conventions; the two active demonstrations use
fictional books and a camera. Corrected case answers remain outside the model input.

Translator v0.8 implemented the first single-call decomposition procedure: read complete
element discussions, separate smaller meanings while retaining their connections, then
construct SPOs and review source coverage in both directions. The book demonstration
also preserves an intended handover. This revision was inspected without tests or new
model calls before the authorized
[2026-10-22 translation-only batch](runs/development/20261022-seven-case-translation-v08/review.md).
That batch completed all seven selected packets structurally, with two first-pass
results and five reference repairs. Source review found correction damage and omitted
meaning, particularly in the longer Sleman input; this is not a semantic-quality pass.

## Run locally without a model

Run commands from this folder. Python 3.10+ and the standard library are sufficient.
The 15 included source XML snapshots make packet verification independent of other folders.

```powershell
python -X utf8 -m spo_legal check-packets --manifest deprecated/data/selection_manifest_substantive.json
python -X utf8 -m spo_legal validate deprecated/data/examples/bondowoso_ad2.representation.json
python -X utf8 -m spo_legal validate deprecated/data/examples/synthetic_sections.representation.json
python -X utf8 -m spo_legal run --packet deprecated/data/packets/bondowoso_ad2.json --provider fixture --representation deprecated/data/examples/bondowoso_ad2.representation.json --output-dir runs/fixtures
python -X utf8 -m unittest discover -s tests
```

The fixture path exercises validation and saved artifacts using a supplied representation.
Its reconstruction is deterministic SPO notation, not model-generated Indonesian.
The supplied Bondowoso representation is a historical researcher draft, not gold.
The [section fixture](deprecated/data/examples/synthetic_sections.representation.json) is fictional
technical data illustrating a cross-section grounds reference, not a model translation.

## Run a model experiment

Copy `.env.example` to an ignored `.env.local`, then supply credentials and stage model
names. No env file is automatically discovered. Model commands incur API usage.

```powershell
python -X utf8 -m spo_legal run --packet deprecated/data/packets/wonosari_ad2.json --provider gemini --env-file .env.local --output-dir runs/development/translator-baseline
python -X utf8 -m spo_legal verbalize --representation deprecated/data/examples/bondowoso_ad2.representation.json --provider gemini --env-file .env.local --output-dir runs/manual/bondowoso
```

Use `translate` to generate and validate/repair an SR without reconstruction. It needs
only the translator model. The accepted SR can be reconstructed later with `verbalize`:

```powershell
python -X utf8 -m spo_legal translate --packet deprecated/data/packets/wonosari_substantive.json --provider gemini --env-file .env.local --output-dir runs/development/sr-generation
python -X utf8 -m spo_legal verbalize --representation "runs/development/sr-generation/<run-id>/05_final/representation.json" --provider gemini --env-file .env.local --output-dir runs/development/reconstruction
```

`run` still performs the full round trip. Each operation creates its own run; reconstructing
a saved SR does not change its original run or repeat translation. `translate` writes the
accepted SR and structural validation to `05_final` without `04_verbalization` or a
reconstruction file. Structural acceptance does not assess semantic faithfulness.

The example above uses the substantive Wonosari packet. Fifteen substantive development inputs
are now listed in [deprecated/data/selection_manifest_substantive.json](deprecated/data/selection_manifest_substantive.json).
For a new batch over those manually prepared inputs:

```powershell
python -X utf8 scripts/run_batch.py --manifest deprecated/data/selection_manifest_substantive.json --env-file .env.local --output-dir runs/development/new-development-iteration
```

Add `--translation-only` to generate SRs for the batch without reconstruction.

The batch runner requires a new directory and verifies packets before calling a model.
Its default manifest still selects the earlier Ad 2 inputs. The new packets enter the
current pipeline for joint v0.2 translation. The earlier event-object batch was run on
2026-10-20; four cases completed and one failed correction validation. Corrected examples
are separate manual derivatives, not model outputs. Use a new output directory for each
later model iteration.
It reads only local project data and explicit configuration. Installing this package
with `python -m pip install .` is optional; direct module execution works from the checkout.

| Setting | Current behavior |
| --- | --- |
| Credentials | Process `GEMINI_API_KEYS` or `GEMINI_API_KEY`, otherwise the explicitly supplied env file |
| Models | CLI stage override, stage env setting, then shared `NL2LEGAL_MODEL`; `translate` does not load or require a verbalizer model |
| Translator | Few-shot with two fixed synthetic pairs; `--prompt-style zero-shot` omits them |
| Output mode | Schema by default; `--output-mode json` is an explicit alternative |
| Temperature | Default 1.0; `--temperature` accepts 0–2 and applies to every model stage |
| Output tokens | `--max-output-tokens` sets a per-call ceiling; defaults: staged 24,576, direct/standalone verbalization 8,192 |
| Request timeout | Default 90 seconds; Gemini maximum 120, chat-endpoint maximum 86,400; select a suitable deadline explicitly for local generation |
| Reference repair | At most two eligible corrections; `--reference-corrections 0` or `1` changes the bound |
| New CLI outputs | Timestamped directories under `runs/development`, or the explicit `--output-dir` |

Invalid final output stops before verbalization. Correction now requests proposed edits;
Python checks the scope and assembles the SR while preserving existing labels and
unaffected records. Each attempt retains edits, assembled output, and separate checks.
These check reference integrity and edit boundaries, not source meaning. HTTP retries
are separate from correction calls; there is no automatic model or schema fallback.

The CLI output and `run.json.usage` summarize model calls, HTTP attempts, and reported
input/output/cache/thinking/total tokens, with a breakdown by stage. Batch `summary.json`
contains the same report per case and in aggregate. These are sums of available provider
counters, not monetary estimates. `usage_complete: false` flags missing input/output/total
usage or unreported attempts; missing counters remain `null`. Cached input and thinking
tokens are not added again to the provider's total. Fixture stages report zero model usage.

## What has been demonstrated

The retained [five-case batch review](runs/development/20261008-five-case-baseline/review.md)
records five completed Ad 2 round trips using translator v0.4, correction v0.3, verbalizer
v0.2, and schema v0.1. One core passed initially, three after one correction, and one
after two. Reviews still found omitted qualifications, missing links, and reconstruction
supplying meaning absent from the graph. Researcher confirmation remains pending.

The 2026-10-14 substantive five-case batch completed with translator v0.6, correction
v0.5, verbalizer v0.4, and schema v0.2. Source review found meaning errors despite
structural completion. The [corrected development examples](deprecated/data/examples/reviewed_five_case_v02/review.md)
preserve the original outputs and clarify the target for the next prompt revision.

The [run index](runs/index.json) also identifies the earlier successful manual-draft
verbalization. Requests, responses, and cores remain byte-preserved in the staged layout.
The event-object batch used translator v0.7, correction v0.6 and verbalizer v0.5,
with the section-based schema and bounded reference repair. Its
[2026-10-20 five-case review](runs/development/20261020-five-case-events-v07/review.md)
records two first-pass completions, two completions after one reference correction,
and Wonosari's failed correction, which introduced a self-reference. Source review found
omissions, wrong referents, and reconstruction filling gaps despite structural acceptance.
Initial attempts, corrections, requests, and final outputs remain separate and unchanged.

Correction v0.7 now uses restricted edits and deterministic assembly. Focused offline
checks cover scope enforcement, fresh feedback, accepted-core routing, and the Wonosari
regression. The translator, demonstrations, and verbalizer are unchanged. The
[restricted-edit live batch](runs/development/20261020-restricted-edits-v07/review.md)
completed all five cases: one initially valid, four after one repair. Scope checks
passed, but Bondowoso and Sidoarjo repairs erased meaningful targets by replacing them
with `null`. Structural completion therefore does not establish translation quality.

The project has no held-out semantic accuracy result or independent legal inference
result. Prompt alignment and the latest development run are complete. The next iteration
will address the recorded translation, correction, and reconstruction failures. Each work
item is discussed and approved separately; frozen evaluation on fresh judgments comes later.
