# Follow one run through the code

The runtime is a small standard-library Python package. Its path is prepared packet →
translator → structural validation → eligible reference repair → accepted semantic core →
source-free verbalizer → saved reconstruction → researcher review.

The separate `evaluation/` package owns reconstruction judgment and aggregation.
`evaluation/prompts.py` exposes `compile_reconstruction_judge(source_text=...,
candidate_text=...)`, loading a versioned Markdown template into the existing
`CompiledPrompt`. `schema.py` validates the report and exact evidence; `procedure.py`
uses shared recorded calls; `aggregation.py` counts verdicts and retains coverage,
JSON/CSV reports and reaggregation. `execution/evaluation.py` supports standalone
saved pairs and shared integration helpers; `evaluation_configuration.py` resolves
a separate judge runtime. The regular case/batch execution calls that same evaluator
when configured after reconstruction. Its direct-SR template remains a draft.
See [EVALUATION_EXECUTION.md](EVALUATION_EXECUTION.md) for inputs and artifacts.
This increment has source inspection only, without tests,
compilation, prompt execution, fixtures, or model calls.

The 28 October execution extraction gives that flow explicit owners:

```text
CLI / scripts/run_batch.py
  → execution.batch.execute_batch()      checked packet list and batch policy
  → execution.case.execute()             one packet or supplied SR
  → translation method                  direct or staged procedure
      → execution.calls.RecordedCalls   model preparation/completion
      → execution.recording.RunRecorder artifacts, metadata and structural reports
  → correction.procedure                optional eligible final-SR repair
  → reconstruction.procedure            optional source-free reconstruction
```

Configured experiments enter through `scripts/run_experiment.py` or
`python -m spo_legal.execution.experiment`. `execution/configuration.py` resolves
project-relative settings and constructs the existing adapter without reading
credentials or making requests. `execution/experiment.py` passes that resolved runtime
and its settings to `execute_batch()`. Configured runs additionally save `experiment.json`
and `packets.json`, with cases under `cases/<packet_id>/<run_id>/`. Server lifecycle
remains independently owned by `serving/`. Initial implementation had source inspection
only; the later [two-case Gemini check](../runs/development/g2/review.md) completed the
config-driven direct path. Endpoint and other procedures were not exercised there.

Start with `execution/case.py` to follow one run, then `calls.py` for the model boundary
and `recording.py`/`layout.py` for saved evidence. `execute_batch()` is a Python API;
`execution.batch.main()` only parses flags and prints progress. The batch API accepts
an explicit project root and an optional progress callback, and returns `BatchResult`.
It preserves JSON/CSV manifest handling, selection provenance and unstarted packet IDs.

The extraction retains layout v3, CLI flags and prompt versions. The follow-up root
cleanup removes `pipeline.py`, `batch.py`, `artifacts.py` and `usage.py` after updating
active callers. Import execution capabilities from `execution/` directly.
Experiment configuration and the single-condition case hierarchy are now implemented.
Per-stage provider routing, comparison conditions and the revised direct-call output
layout remain future work. SR parsing and structural validation live in
`representation/schema.py`. No tests, compilation,
fixture runs or model calls were performed for this extraction; review was source-only.

Afterward, the explicitly authorized [Bale Bandung direct/staged verification](../runs/development/20261028-r1/review.md)
completed both Gemini translation-only executions through these modules. Direct used
one call; staged passed all three internal stages. Both final SRs passed structural
checks, using four calls/attempts and 33,152 reported tokens without repairs or
reconstruction. Source review found remaining location and graph-decomposition errors.
This later execution evidence is distinct from the extraction's source-only review;
batch, correction, reconstruction and frozen sectionizer loading remain unexercised.

## Technical retries and output budgets

Storage now uses `storage.py`: normalized extended Windows paths, short temporary
names and four local replace attempts (50/150/300 ms waits). New layout v6 uses
`cases/c0001/<8-character-id>/`; full packet IDs and timestamps stay in metadata.
Stage paths and all retained historical outputs are unchanged. Packet mappings are
saved in summary.json and packets.json; standalone evaluation also uses compact cases.

Batch/case startup performs a read/write/replace storage preflight before model calls,
recording free space as a snapshot. Progress snapshots are noncritical; failed writes
become recording_warnings. Essential response/core storage remains critical. Model
submission intent is persisted before runtime execution, with unknown attempt/token
counts until a response or failure supplies them. It is conservative evidence of a
potentially billed request, not proof of submission. Unexpected failures therefore
cannot silently yield complete usage for only the earlier stages.
Initialization errors attempt a terminal summary; a permanently unwritable disk can
also prevent failure logging. No model-call retry is triggered by a local storage error.
This storage increment received source inspection only, without tests or live runs.

The shared chat/SSE transport now wraps each request in a bounded retry loop.
`models/retry.py` defines the policy; connection loaders validate optional
`"retry": {"max_attempts": 3}`. OpenRouter defaults to three total attempts;
chat_endpoint defaults to one. Set max_attempts to 1 to disable retries.
Gemini retains its separate pre-existing policy. Translation schemas/prompts are unchanged.

Retryable failures are HTTP 408/429/500/502/503/504, corresponding explicit streamed
provider errors, temporary network failures and streams ending without a completion.
Waits are 5 then 15 seconds. Retry-After can extend a wait up to 60 seconds; a larger
server-requested wait stops automatic retry rather than retrying too early.
Each attempt has its own configured request timeout. Credentials/configuration errors,
local artifact errors, completed malformed JSON, invalid SR and output-limit exhaustion
do not trigger this loop. No model/provider/key fallback or semantic correction is added.

The same serialized request is resent for the failed stage. Completed earlier stages
are retained. Evidence is organized as:

```text
<stage>/transport/
  progress.json               # current attempt or final aggregate
  attempts/
    01/
      progress.json
      response.sse
      response.partial.txt
      reasoning.partial.txt
    02/                       # only if retried
      ...
```

Root metadata aggregates reported token counters over attempts; native_usage is the
last attempt's provider report. reported_cost sums known costs; cost_complete and
usage_complete identify missing reports. Per-attempt records preserve the original
reports and response IDs. Do not sum root aggregates together with their child attempts.
Partial generations are never concatenated or passed downstream. Failed attempts can
still be charged. Explicit provider-failure events are distinguished from a silent
disconnect; this does not certify remote cancellation or complete billing.
After retries are exhausted, the existing batch stop policy still applies. An uncertain
last request can stop the batch even with stop_on_failure false.

finish_reason length is reported as output_limit_reached, including when the stream
ends without a final DONE marker. output_budget records the requested maximum,
reasoning settings and exhaustion flag. The available content/reasoning and usage are
retained; even parseable truncated content is not accepted as a complete response.
No automatic token increase, reasoning change or JSON continuation is performed.

On most OpenRouter providers, max_tokens includes reasoning and visible answer tokens.
Reserve room for both; lowering supported reasoning effort or setting a supported
reasoning budget can leave more room for JSON. Larger allowances must still fit the
model's output/context limits. If the task remains too large, split semantic work at
the pipeline level with shared context/identities; this is deferred translation design.
See [OpenRouter reasoning documentation](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens)
and [error handling](https://openrouter.ai/docs/api_reference/errors-and-debugging).
The current adapter supports reasoning_effort, not a separate reasoning.max_tokens knob.

This implementation received source inspection only: no automated tests, compilation,
fixture execution or live model calls were performed for the retry changes.

## Responsibilities

Staged v0.18 makes four interpretation calls and one label-completion call, then
compiles tree relationships and collects final SR v0.2 in code. Stage names and output
directories remain compatible; translation_encoding is now labels plus compilation.
prompts.py places each element's original resolved passages next to its divided units
and, for labels, accepted trees. The whole element remains the context scope.

compilation.py traverses accepted edges and explicit AND/OR. Statement/group IDs are
assigned deterministically without colliding with semantic/unit IDs. Identical triples
are reused within a unit. Complex OR branches get full AND bundles; content refs reuse
the referenced root's records. No connector or predicate is inferred from text.
The model supplies exactly the pending ID-to-label dictionary; changed keys are rejected.
The existing preservation check guards the compiler's output before final graph checks.
The implementation initially had source inspection only. The later authorized
[v0.18 pilot](../runs/development/v18t2di_none/review.md) completed both cases through
label completion, compiler persistence and first-pass graph checks, with no correction.
No separate test suite or independent semantic evaluation was run. The accepted live
trees contain AND/OR but no content refs; source-meaning defects remain.

The preceding v0.17.1 made five separate model calls, including model-written SPOs:

contracts.py supplies portable provider shape/scalar-ID constraints. Local checks also
reject invalid dictionary IDs, blank text, duplicate group members and null standalone
links. DeepInfra rejects propertyNames, so the provider schema does not require that
keyword, schema negation or uniqueness support. trees.py/decomposition.py check primitive
edge/record/member shapes before preservation. preservation.py accepts either a property
AND group of connecting statements or full bundles, checking all nested edges separately.
OR/content bundles stay explicit. Source membership/reference scope and retained-edge
coverage remain contextual checks; source meaning remains a semantic-review task.
The shorter prompts retain seven demonstrations. The authorized two-case compatibility
rerun is retained under runs/development/v17t2di_none_r2; no separate test suite was run.

`translation/staged/preservation.py` verifies that encoding retains the unpacked
edges and AND/OR group leaf coverage. It does not assess source meaning or synthesize
omitted links. `trees.py` now accepts root content conjunctions and checks same-section,
non-heading, acyclic content refs. Participant conjunctions remain property targets.
These forms preserve direct SPOs without turning a participant into an event.
Eight connected chains demonstrate the current contract, with label-only final responses.

| File | Responsibility |
| --- | --- |
| `translation/staged/compilation.py` | Compile tree edges, AND/OR and content refs into deterministic SPO/group records and retain their tree paths. No source interpretation. |
| `translation/staged/handoffs.py` | Derive each next input; preserve division descriptions; complete/check final graph at encoding; retain invalid candidates and all graph errors. |
| `translation/staged/trees.py` | Inspect property-tree shape/root membership with precise paths; record pending names for encoding; declare explicitly wrapped literal values without guessing or merging identities. |
| `translation/staged/references.py` | Check complete minimal rewrites and derive an inspection diff; no model coordinates or deterministic semantic repair. |
| `translation/staged/decomposition.py` | Check recursive units, exact continuous spans, child containment, sibling order, record ownership, section membership and unknown-marker coverage. |
| `translation/staged/graph.py` | Deterministically collect already-written SPOs/groups and derive mappings; no abstract-alias rewrite, generation or semantic extraction. |
| `translation/staged/system.py` | Coordinate inventory, references, division, unpacking and label completion as separate calls, then deterministic compilation/assembly. |
| `translation/staged/contracts.py`, `prompts.py`, `prompt_templates/` | Define five schemas/templates and eight fictional chains; keep each element's source and units adjacent. The last response contains only requested labels. |

Start at `system.py`, then read the five handlers in `handoffs.py` and their schemas/templates.
Use division's `descriptions.json`, unpacking's `output.json`/`inspection.json`,
and encoding's `output.json` (model labels), `compiled.json` (code SPOs/groups with
record_sources tree paths) and `declarations.json` (literal allocations) to inspect the handoffs.
The next stage's `input.json` retains the resolved text; duplicate resolved/tree files
are no longer generated. No tests, compilation, fixtures or model calls accompanied v0.15.
`02_translation/06_assembly` contains code-produced mappings/validation, not a sixth
model response. See the [current contracts](TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline).
Later sections describing two/three-call versions are retained historical notes.

Staged v0.7 extends the intermediate contract in `translation/staged/contracts.py`:
`decomposition.py` locates one or more exact source fragments per unit, checks continuous
cross-line spans and sibling order, and records connection cue candidates/coverage.
`graph.py` checks unit/connection mappings and represented unknown markers before
assembling the unchanged v0.2 core. `reconstruction/procedure.py` records a literal
`_unk_` preservation check alongside the source-free verbalizer response. These are
structural safeguards; boundary selection and semantic attachment still need review.

The OpenRouter adapter is `models/adapters/openrouter/`. Its settings module validates
credential-free routing; runtime maps neutral requests to messages, reasoning.effort,
strict response schemas and explicit provider preferences. The model ID stays in the
experiment, while the key is loaded lazily from its env-variable reference. Initial
support uses one model across enabled stages, with case concurrency 1.

`models/chat_transport.py` is shared by chat_endpoint and OpenRouter. It preserves
raw SSE, partial content/reasoning, progress, provider diagnostics and usage. Each
adapter retains its network/identity policy: local endpoints bypass environment
proxies and require exact model IDs; OpenRouter honors environment proxies and accepts
only explicitly configured aliases for the same model snapshot. Gateway responses
record the returned model, serving provider when reported, response ID and native
usage/cost. Technical retries follow the connection policy above; no model fallback
or output-mode downgrade is introduced.
The old chat_endpoint/client.py implementation was moved into this shared module.

The serving/endpoint increment connects `models/adapters/chat_endpoint/` to
`execution/calls.py` through `ModelRuntime`. Calls preserve streaming evidence under
their ordinary stage directory and return final content to the same translation,
validation, correction and reconstruction procedures. `serving/` owns installation,
downloads, launch, monitoring and owned-process shutdown. Separate component configs
live in `configs/serving/`, `configs/connections/` and `configs/generation/`.
The global experiment resolver is described above; per-stage routing remains pending. See the
[serving guide](../spo_legal/serving/README.md). This increment has static verification
only; the retained Spark pilot used the earlier diagnostic route.

`scripts/start_model.py` is the thin foreground serving entry point. Its JSON profile
configures sequence capacity and memory/context budgets. The supervisor publishes a
fresh connection file after readiness; the shared experiment selects that connection.
Lazy adapter initialization is locked, while HTTP handlers and streamed state are
separate per call. Serving metrics expose running/waiting requests and cache pressure.
Case concurrency, stage order and batch records remain execution responsibilities;
multiple simultaneous owned engines are still blocked by the serving workspace lock.
The two-sequence Qwen 4B profile has source inspection only, with no runtime comparison.

The 29 October model extension adds native BF16 Gemma E4B and SEA-LION E2B profiles
alongside Qwen 4B/9B. Serving validates the configured family-specific reasoning parser
and cached templates, plus Gemma's supplied generation config. Both families use the
existing chat adapter's thinking switch; exported connection identity includes the parser. Gemma generation
profiles and matching direct experiment examples require no translation-specific model
branches. The extension has static verification only; DGX startup remains unverified.

Endpoint experiments now use `execution/scheduling.py` for concurrency above 1.
The bounded pool runs independent cases; `batch.py` alone updates active/unstarted
membership, result rows, aggregate usage and elapsed time. SIGINT/failure stops new
dispatch and drains active workflows. The sequential path and each case's stage
dependencies are retained. Gemini concurrency above 1 is rejected. Static review only.

The `staged` system is implemented. The earlier v0.3 run completed Bale Bandung
structurally, rejected Bondowoso at references and truncated Sleman's decomposition;
see [its source review](../runs/development/20261027-a3/review.md). No fixes or tests ran
during that batch. Current `translation/staged/system.py` coordinates two
recorded calls. `references.py` checks the model's complete minimally rewritten
passages and derives source/output diffs for inspection. `decomposition.py`
checks the returned nested units and saves the actual inspection tree, and `graph.py`
collects the v0.2 core while preserving established objects and source section order.
`contracts.py` owns the intermediate schemas/check helpers. `prompts.py` loads two
templates and four connected fictional demonstrations. Current staged prompts
are v0.12: decomposition receives resolved text/entities and prepared scope, then
code consumes that nested SPO output directly. Original text stays outside downstream model input for
external inspection. Reference contract v8 returns entity referents and full rewritten
passages, without model-generated locations. `references.py` checks IDs/order, line
breaks and unknown-marker counts. Its token/whitespace alignment derives only an audit,
never edit placement, semantic validation or automatic repair. rewrite_audit.json
records every detected source/output change and explicitly leaves meaning unassessed.
`execution/calls.py` merges configured per-stage generation controls over the global
profile; requests retain the exact resulting settings. Morph's low reference-stage
reasoning therefore does not lower decomposition's global high setting.
The later annotation attempt received one response per selected case and rejected all
three at reference validation. See `runs/development/20261027-annot2/review.md` for its
path recovery, exact source changes and semantic-span findings. Downstream calls remain
unexercised in that older attempt; no code/prompt fix or automated tests were performed during it.
Recorded mappings are traceability, not semantic proof.

`translation/staged/scopes.py` projects the packet's `analyses` alongside passage/context
text and derives ordered section containers. Reference rendering preserves that index;
decomposition checks exact container IDs, headings and unit-to-section membership.
Graph consumes the retained index and checked decomposition. The final core still uses
v0.2 sections, with article context in container headings and a case-wide dictionary.
Staged requires explicitly prepared membership; older manual inputs have six structured
copies at `data/development/staged/`. No archived input or historical output is rewritten.
V0.4 and those copies have source inspection only, with no tests or model calls.

`models/contracts.py` carries `max_output_tokens` on `ModelRequest`. CLI and batch options
reach `execution.case.execute`, which selects a 24,576 staged default or the existing 8,192
default for other modes. Gemini serializes the chosen value as `maxOutputTokens`.
Run provider settings, batch settings and saved requests retain the actual ceiling.

`TranslationServices.save_artifact` lets a system save parsed outputs and stage reports
through the runner's deterministic artifact mapping. `execution/case.py` records internal
failures and unrun dependent stages. `execution/batch.py` owns stop/continue between cases;
`--no-stop-on-failure` never bypasses a failed intermediate inside a case. Staged defaults
to correction off and batch stopping on; direct retains its previous defaults. Optional
`--correction` uses existing final-SR reference repair only. Intermediate repair is not
implemented. The current final-SR fixture cannot simulate staged calls and is rejected
for staged execution before run creation.

The [serving component](../spo_legal/serving/README.md) owns private vLLM deployment,
process/resource monitoring and acquisition. `models/adapters/chat_endpoint/` connects
an explicit endpoint to this pipeline without local PID dependencies. The old Kaggle
and standalone workflows are archived under `deprecated/small_lm/`; they are outside
the installed package. The direct-only diagnostic exporter and compatibility commands
were retired. Runtime files use `work/serving/`, with a link to the original cache and
environment on the existing DGX. The 26 October Qwen pilot exercised the earlier route;
the new adapter and refactored serving increment have static inspection only.

| Module | Responsibility |
| --- | --- |
| [__main__.py](../spo_legal/__main__.py) | Parse CLI options and return a success/failure code |
| [packets.py](../spo_legal/packets.py) | Verify source hashes/slices/manifests and project permitted translation input |
| [prompts/common.py](../spo_legal/prompts/common.py) | Shared prompt records, resource loading, hashing, and readable JSON |
| [translation/contracts.py](../spo_legal/translation/contracts.py) | Define recorded generation services and the unchecked translation result |
| [translation/registry.py](../spo_legal/translation/registry.py) | Select `direct` or `staged` explicitly |
| [translation/staged/scopes.py](../spo_legal/translation/staged/scopes.py) | Project prepared article/element membership and derive fixed section containers |
| [translation/direct/system.py](../spo_legal/translation/direct/system.py) | Perform the existing input projection and one initial generation |
| [translation/direct/prompts.py](../spo_legal/translation/direct/prompts.py) | Own the direct v0.10 compiler, demonstrations, and their resource loading |
| [representation/schema.py](../spo_legal/representation/schema.py) | Parse JSON, check the core and dependencies, and provide a generation schema |
| [correction/edits.py](../spo_legal/correction/edits.py) | Define permitted repairs, check edit authority, and assemble an SR copy |
| [correction/prompts.py](../spo_legal/correction/prompts.py) | Compile the v0.7 repair request and load its own template |
| [correction/procedure.py](../spo_legal/correction/procedure.py) | Own eligibility, correction attempts, edit application and preservation checks |
| [reconstruction/prompts.py](../spo_legal/reconstruction/prompts.py) | Compile the source-free v0.7 request and provide fixture rendering |
| [reconstruction/procedure.py](../spo_legal/reconstruction/procedure.py) | Reconstruct an SR using recorded calls and retain the resulting prose |
| [models/contracts.py](../spo_legal/models/contracts.py) | Define neutral requests, prepared requests, completions, failures and the runtime interface |
| [models/runtime.py](../spo_legal/models/runtime.py) | Construct the installed model adapter without loading credentials or calling it |
| [models/adapters/openrouter/runtime.py](../spo_legal/models/adapters/openrouter/runtime.py) | Serialize the selected hosted model, reasoning, schema and upstream preferences |
| [models/adapters/openrouter/settings.py](../spo_legal/models/adapters/openrouter/settings.py) | Validate credential-free routing profiles and generation controls |
| [models/adapters/openrouter/client.py](../spo_legal/models/adapters/openrouter/client.py) | Own gateway network policy and explicit same-snapshot model aliases |
| [models/chat_transport.py](../spo_legal/models/chat_transport.py) | Shared streamed HTTP, partial artifacts, safe diagnostics and usage conversion |
| [models/adapters/gemini/runtime.py](../spo_legal/models/adapters/gemini/runtime.py) | Bind stage requests to the Gemini client and lazy settings |
| [models/adapters/gemini/settings.py](../spo_legal/models/adapters/gemini/settings.py) | Own Gemini credential loading and stage model selection |
| [models/adapters/gemini/client.py](../spo_legal/models/adapters/gemini/client.py) | Own Gemini request formatting, bounded HTTP calls, response parsing and counter conversion |
| [models/transport.py](../spo_legal/models/transport.py) | Classify urllib/DNS/TLS failures without exposing exception text |
| [errors.py](../spo_legal/errors.py) / [diagnostics.py](../spo_legal/diagnostics.py) | Shared safe categories and provider-neutral failure guidance |
| [execution/case.py](../spo_legal/execution/case.py) | Coordinate requested operations and final acceptance for one input |
| [execution/batch.py](../spo_legal/execution/batch.py) | Reusable manifest execution, aggregate records and a CLI wrapper |
| [execution/calls.py](../spo_legal/execution/calls.py) | Prepare model requests and retain successful or failed completion evidence |
| [execution/recording.py](../spo_legal/execution/recording.py) | Write artifacts, run metadata and structural reports |
| [execution/layout.py](../spo_legal/execution/layout.py) | Map stages to fixed output paths deterministically |
| [execution/usage.py](../spo_legal/execution/usage.py) | Aggregate normalized counters and identify incomplete usage reporting |
| [run_batch.py](../scripts/run_batch.py) | Thin checkout entry point for the shared batch runner |

## Prepare and verify input

The active preparation route is audit -> Luna selection/building -> packet export.
See [DATA_PREPARATION.md](DATA_PREPARATION.md) for the input/output boundary and
commands. Root-level `data_preparation/` owns reusable audit, XML reading, collection
planning and export code; `configs/data_preparation/` owns settings and source exclusions.
Root `scripts/` exposes thin launchers.

The [Luna sectionizer](../data_preparation/codex_luna_sectionizer/README.md) retains its
prompts, schema, helpers and named batch evidence together under `data_preparation/`. It selects
examined article/charge and complete element reasoning, including Ad 1, with exact
columns for same-line boundaries. Setup becomes context; the final overall conclusion
is excluded. Packet `analyses` references existing `passages`/`context` text.

New builder 0.9.3 freezes `data_preparation/xml_source.py`, `paths.py` and the relocated
`representation/schema.py` package dependency. Runtime 1.3 selects the schema path from
the authenticated archive: new batches use `spo_legal.representation.schema`; older
batches load their original `spo_legal.schema`. It also reads older archive paths
containing the original finder module, without requiring live deprecated code.
Historical source paths resolve centrally; completed case contents
and code archives were not rewritten. `batch.py` and `progress.py` remain separate.
Only `not_run` rows resume. Successful builds remain pending content review.

`data_preparation/export.py` checks report/packet/source agreement and applies an
explicit review, exclusion and optional exact article-label policy. It copies whole
packets into `data/nl_packets/<dataset_id>/`, with a translation manifest, selection CSV
and export summary. The default requires accepted supplied review decisions. Export v1.1
adds an audit-backed category index and pins reference counts. `catalog.py` joins audited
source identities; `sampling.py` implements deterministic quotas and seeded draws;
`splits.py` selects mixtures, stratifies whole judgments and writes nested training CSVs.
`scripts/make_dataset_splits.ps1` launches it. Configuration defaults to theft-only,
seed 42 and 80/10/10, with an empty optional training-size list. Article-specific packet
derivatives remain later work. No export/split/model run or automated tests were performed.

`check_packet()` still verifies XML bytes and exact line/column slices; `check_manifest()`
also checks identities and selection metadata. The verifier resolves missing historical
`data/sources/` references under `deprecated/` and old Luna paths under `data_preparation/`.
Manual manifests now point to archived
packets; archived packet contents and source hashes are unchanged. Active runtime
prompt examples remain with translation code, separate from those development drafts.
The translation batch runner and `check-packets` require an explicit manifest/input.
`read_manifest()` accepts existing JSON or a single-split CSV and checks recorded packet
hashes. It rejects the mixed `membership.csv` table. Batch metadata records selection
path/hash and role; model prompts still receive only the existing packet projection.

## Compile the translator request

The CLI has three model operations: `translate` saves SR only, `run` translates and
reconstructs, and `verbalize` reconstructs a supplied SR. `execute(translation_only=True)`
uses the ordinary translation/validation/repair path and stops after saving accepted
final SR/validation files. It cannot be combined with `verbalize_only=True`.

`--translation-system direct` is the default. The registry rejects unknown systems
before a run directory is created. `DirectTranslationSystem.translate()` calls
`translator_input()`, records its result through `TranslationServices.save_input`,
compiles the existing prompt, and requests one generation through
`TranslationServices.generate`. It returns the raw candidate, original selected source
and expected schema version. The case runner requests final validation and invokes
the correction procedure only when enabled and eligible. Methods declare their internal
stage names through `TranslationSystem.stages`; direct declares none and staged declares
its two calls. Deterministic assembly is recorded separately and consumes no model
usage. `TranslationStageError` identifies a failed handoff for shared execution.
Standalone `verbalize` does not select or invoke a translation system.

`translator_input()` selects only passage/context IDs and text. `compile_translator()`
loads the direct system's Markdown template and, in few-shot mode, two fixed synthetic
pairs from `translation/direct/prompt_templates/`. The refactor initially moved these
resources without byte changes; the subsequent v0.9 revision updates both. The compiler
is `translation/direct/prompts.py`; the shared input projection
is `packets.translator_input()`. Correction and reconstruction own their separate
compilers and templates. No root compatibility modules duplicate their implementations.
`prompts/common.py` supplies `CompiledPrompt`, which stores separate instructions and
user data with versions and hashes.
`readable()` is a combined inspection view rather than the API request body.
Its `schema_version` identifies the SR format; correction additionally supplies its own
`response_schema` and `response_contract`. The active translator
uses v0.2 with matching section-based instructions and examples. The prompt version is
0.10; fixed demonstration IDs and hashes distinguish revised examples from historical runs.
Only the packaged fictional pairs are loaded. Corrected development drafts and review
metadata are not discovered or injected as answers. The same compiler handles event
objects and claim references through the existing schema; no extra extraction call is added.

V0.10 changes only the direct instructions/demonstrations and recorded prompt version:
prefer a direct SPO when sufficient, separate identifying descriptions from relationships,
check participant roles and construct event statements before their claim groups. It
was exercised by the [v0.10 five-case batch](../runs/development/20261026-direct-v010-five-case/review.md):
four structural completions and one correction-cycle rejection, with serious remaining
meaning errors. No tests or reconstruction were run. Runtime orchestration, schema and
correction remain the preceding mechanisms.

V0.9 orders the prompt as complete discussions -> shared referents/minimal mention
substitution -> recursive decomposition with attachments -> connected SPO graph ->
packaging and source audit. This all happens within the same `generate` invocation;
Python neither rewrites source text nor receives a decomposition tree. Event properties
prefer event subjects, while statements remain claim references. The revised book pair
demonstrates alias reuse and nested purposes; the camera pair demonstrates a joint event,
evidence and conclusion references without a cycle. The authorized
[v0.9 five-case run](../runs/development/20261026-direct-v09-five-case/review.md) exercised
the updated prompt: four accepted SRs and one initial cycle rejection. Source inspection
found meaning errors even in accepted outputs. No tests or reconstruction were run.
These are prompting conventions, not independently verified internal stages.

The preceding v0.8 revision introduced chunk-first decomposition and was exercised by the
authorized
[seven-case translation-only batch](../runs/development/20261022-seven-case-translation-v08/review.md).
All cases completed structurally and usage was recorded; source review found meaning
errors. No automated tests were run.

In `execute()`, `save_prompt()` saves the exact role text and submits a neutral
`ModelRequest` to `ModelRuntime.prepare()`. Its `PreparedRequest` contains the
credential-free provider body, encoded bytes, and generation settings used in saved
metadata. The Gemini adapter delegates to the existing `build_request()` and
`encode_request()` functions in its own `client.py`, preserving the request encoding
and output configuration. Model-runtime contracts use the shared `InputError` from
`errors.py`, without depending on SR validation for that error class.

## Execute and retain the response

`completion()` invokes `ModelRuntime.configure()` lazily when a model stage is entered,
then delegates execution to `ModelRuntime.complete()`. Model names, credentials and
provider request formats belong to the runtime, not the direct system or run controller.
The installed Gemini adapter keeps the existing precedence: CLI model overrides,
stage env values, then the shared model setting. Credentials enter only the HTTP header
and are excluded from artifacts and diagnostics.
Translation-only configuration disables verbalizer model loading, including validation
of an unused verbalizer name; the translator remains required. The normal full run
continues to require both models.

`Gemini.complete()` uses the selected model, request, and route for at most two transient
HTTP attempts. Permanent conditions stop. It collects visible text, finish reason,
returned model version, numeric usage, and attempt information. Empty, malformed, and
incomplete responses fail explicitly. `classify_transport()` uses known exception types
and numeric codes without copying credential-bearing exception strings.

The default runtime is created by `models/runtime.py`. Python callers may instead pass
`execute(provider=<matching-name>, model_runtime=<ModelRuntime>)`; the injected runtime
owns preparation, model selection, execution and credential-free metadata. A fixture
run cannot receive a model runtime. A hosted-model adapter and external model-profile
file are not implemented by this extraction. The CLI obtains available providers from
the runtime module, and the batch runner passes its selected `--provider` explicitly.

`run.json.translation_system` and batch settings record `direct` or `staged`; standalone
verbalization records no translation system. Existing artifact paths are preserved;
layout v3 adds three subdirectories under `02_translation/` for staged execution.
Final SR validation and accepted-output routing remain shared. Source inspection was
performed initially; the later three-case attempt exercised reference generation and
rejection only, without automated tests or downstream model calls.

The later authorized [five-case direct runtime check](../runs/development/20261025-direct-refactor-five-case/verification.md)
exercised translation, correction, final-SR routing and normalized usage. Four cases
completed; Bondowoso was correctly rejected for a cycle in the repaired graph. All
eight calls returned without transport failures, and the five initial request bodies
matched the preceding v0.8 batch byte for byte. This is execution evidence for those
paths, not a broad-suite result, semantic evaluation or reconstruction check.

## Validate and optionally repair references

`checked_representation()` saves the raw/parsed attempt and structural report. `validate()`
checks exact fields, ID uniqueness, target types, references, logical groups, and cycles
for flat v0.1 or section-based v0.2. V0.2 section IDs/headings must be nonempty, and section
IDs must be distinct. Object/statement/group references resolve across the whole judgment;
section IDs are not content references. Model outputs must match the request's schema
version. It does not assess source meaning.

`reference_only()` limits correction to undeclared references and invalid group members.
`compile_reference_correction()` supplies the current SR, selected source, declared IDs,
section membership, editable IDs, allowed addition sections, and fresh validation errors.
Correction v0.7 requests `reference_edits_v1`, rather than another complete core.

The model proposes additions and replacements. `apply_reference_edits()` independently
checks the current errors, then accepts replacements only for flagged records. New objects
cannot overwrite existing IDs/labels; new statements/groups need globally unused IDs
and must belong to a section containing a flagged record. For flat v0.1 additions,
`section_id` is `null`. Unknown operations, deletions, renaming, moving records, and
duplicate replacements are rejected before assembly.

Only after all edits pass does Python copy the current SR, replace authorized records
in place, and append additions. Unaffected content stays as it was. `validate()` checks
references and cycles on the assembled SR. `correction_preservation()` remains a separate
defensive check for IDs, labels, headings, section order, membership, and unaffected records.
The edit format is separate from the SR format; both v0.1 and v0.2 are supported.

Each attempt is saved under `03_corrections/01/`, `02/`, and so on. `input.json` captures
the selected source, previous assembled representation, and feedback. `response.txt`
retains raw proposed edits; `edits.json` and `edits_validation.json` record parsed edits
and scope/shape checks. When those checks pass, `representation.json`, `validation.json`,
and `preservation.json` record the assembled candidate and its checks. Rejected edits
produce no candidate. A second attempt sees the latest assembled SR and fresh reference
errors, never the preceding edit response. The limit stays two.

Malformed edits, scope violations, cycles, and other nonreference failures stop before
verbalization. Source support and semantic necessity of additions remain review questions.
`run.json` records edit validity separately from candidate validity and identifies the
accepted core. HTTP retries remain separate from correction calls.

## Reconstruct the accepted core

`semantic_core()` accepts an exact valid v0.1 or v0.2 core and returns a deep copy without
flattening sections. `core_sections()` and `core_records()` provide technical traversal
without rewriting the serialized core.
`verbalizer_input()` exposes that core alone. `compile_verbalizer()` loads its separate
instructions; `completion()` saves the raw prose in `04_verbalization/response.txt`
and the completed reconstruction in `05_final/reconstruction.txt`.

The v0.7 template reads explicit scope before composing prose, preserves supplied
wording with minimal grammatical changes, and prohibits added connections, repairs
or narrator diagnostics. Five fictional examples illustrate these boundaries.
Template contents and the prompt version are recorded through the existing compiler;
no new execution step or output format is introduced. Structural validation remains
unchanged, including rejection of empty object labels. The existing literal `_unk_`
presence check cannot establish full fidelity. This prompt revision has source
inspection only; verbalization and judge runs are deferred until translation is ready.

The accepted attempt stays in its original stage folder. `05_final/representation.json`
and `05_final/validation.json` are byte copies of that accepted core and its validation,
rather than the initial invalid attempt. If verbalization fails, the accepted core stays
available while no final reconstruction is produced.

`verbalize` skips translation for a supplied core. The fixture provider skips credentials
and HTTP, using supplied data plus `fixture_rendering()` for deterministic diagnostic notation.
Translation-only fixture runs retain and validate the supplied core without rendering it.

`run.json.mode` distinguishes `translate_only`, `translate_then_verbalize`, and `verbalize`.
`reconstruction_outcome` is `not_requested`, `not_started`, `incomplete`, or `completed`.
Run status describes completion of the requested operation; a completed translation-only
run therefore has a saved SR and no reconstruction.

V0.2 verbalizer input retains section headings, order, membership, and shared objects.
The fixture renderer prints each section's heading and records in order. This is a
deterministic technical rendering, not natural-language reconstruction. See
[SYMBOLIC_REPRESENTATION.md](SYMBOLIC_REPRESENTATION.md) for the representation contract.

## Read completion and verify changes

`RunResult` exposes status, output directory, exit code, failure category/hint, and
translation outcome and usage. Handled failures retain available artifacts and add `failure.json`.
`artifact_layout_version` is 2. Each run includes `review.md` beside
`run.json`, with separate `01_inputs`, `02_translation`, `03_corrections`,
`04_verbalization`, and `05_final` folders as applicable. Paths in metadata are relative
to the run directory. New CLI runs default to `runs/development`; batch outputs are organized by packet under
an explicitly named experiment. No per-run README is generated; see the single
[runs/README.md](../runs/README.md) for artifact order.
`run.json.schema_version` records the detected representation format rather than a
hard-coded v0.1. Unparsed JSON has no detected version; stage prompt metadata separately
records the generation contract. Batch case summaries include the detected version.

At completion or handled failure, `summarize_usage()` reads each recorded stage's
`normalized_usage`. Failed model stages may keep it under `completion_metadata`; fixture stages
have zero model usage. `combine_usage()` aggregates case reports for the batch. Reports
live inside existing `run.json` and `summary.json` files, and the CLI includes the run report.

Gemini's `client.py` converts native token fields into standard counter names and
retains the native numeric fields under `usage`. Shared aggregation contains no Gemini
field-name mapping. Historical runs retain their saved usage reports; reaggregating
older raw metadata without normalized counters reports those counters as unknown.
The active Kaggle bundle manifest now includes the relocated compiler/common modules;
saved bundles, runs and pilot-generation behavior are not rewritten.

`model_calls` counts model-stage invocations; `request_attempts` counts their HTTP attempts,
including retries. Stage names keep reference corrections separate from translation and
verbalization. `reported_tokens` sums the available input/output/cache/thinking/total
counters. Cached input is a subset of input; optional counters are not added to totals.
Missing counters stay `null` when none are reported. Partial sums are marked through
`usage_complete: false`; `unreported_attempts` counts attempts lacking returned counters.
If attempt counts are unavailable, they stay `null`. Completeness requires input, output,
and provider total for every attempt; optional cache/thinking counts can still be unknown.
These reports do not infer billed usage for transport failures or estimate currency cost.

The batch runner accepts `--translation-only`, retains each case's mode and reconstruction
outcome, and updates aggregate usage after every case, including failures. Its default
still performs full round trips. Existing run artifacts are not rewritten by this change.

The existing offline suite covers malformed graphs, boundaries, request bytes/hashes,
resource packaging, provider failures, source slices, and bounded corrections. Optional
wheel building requires local build dependencies; ZIP resource loading is checked independently.

Review source, core, and prose independently after a model run. A valid graph or completed
pipeline is execution evidence; meaning preservation still needs source-conditioned review.
