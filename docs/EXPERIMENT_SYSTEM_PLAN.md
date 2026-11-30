# Experiment System Plan

This document records the system design as each part is discussed and agreed.
It is a planning document, not a description of fully implemented behavior.

Current SLM configuration checkpoint, 12 November: four default-weight models each
have exactly three selected-test100 configs under configs/experiments/slm-default/:
staged.json, direct_compiled.json (direct trees compiled in code), and direct.json
(direct final SR). All use observe, eight concurrent cases and remaining-context
output. Each model also has one configs/experiment_plans/slm-default/<model>.json
plan that loads only that model, checks/runs its three methods, shuts down and
finishes. Four engine profiles remain in configs/serving/slm-default/. Earlier
train5/pilot/split50/test100 configs and the two-model remaining plan were archived
under deprecated/configs/slm-default-before-three-methods-20261112T134641Z/ with
original-path/hash mapping. Historical outputs/data/environment/cache are unchanged.
The earlier plan checkpoint below is superseded. No model calls or tests.

SLM plan checkpoint, 12 November: scripts/run_experiment_plan.py adds optional
explicit sequential model groups. It preflights selected inputs/destinations,
starts an owned server, validates all that model's experiment configs against its
ready connection, reuses the ordinary runner, and verifies shutdown before the
next model. Single-experiment execution is unchanged. The prepared plan selects
Qwen 4B then Gemma E4B, each staged v0.26/observe on the screened test100 with eight
concurrent cases and remaining-context output allowance. Current default serving
profiles and direct/staged templates now allow eight; historical completed-run
configs remain unchanged. See configs/experiment_plans/README.md for ownership,
failure handling and recording. Source/config checks only; no model run or tests.

Current data checkpoint, 10 November: screening v2 calls the actual source/basic/
prepared-input validators and excludes failures. Of 2,208 theft candidates, 2,070
passed and 138 failed `expected_string` for null headings. The new seed-42 80/10/10
allocation is 1,656 train / 207 validation / 207 test, with 100 selected and 107
remainder cases per held-out role. Rejected packets are preserved in `packets/excluded/`
outside experiment lists. Packet contents and validators are unchanged. Earlier
allocation and heuristic reports are archived; no model calls or separate tests.
Passing means current input compatibility, not semantic acceptance. Prior allocation
details below are historical. See [the run record](EXPERIMENT_RUN_LOG.md).

Data checkpoint, 9 November: the active recipe `configs/data_preparation/theft_export.json`
selects all ten completed theft batches and exports mechanically valid, source-linked
candidates into `data/nl_packets/theft/v1/`, with review status still pending. The actual
export completed with 2,208 included out of 2,398 assigned cases; exclusions are recorded
in its selection table. No model calls or separate automated tests were performed. The older
mixed preparation-check collection is retired. Other categories will have separate
collections. The authorized 80/10/10 split completed with metadata at `theft/v1/splits/` and
1,766 train / 221 validation / 221 test cases, seed 42, whole-judgment allocation and
no small subset files. Packets are stored once under `packets/train/`,
`packets/validation/` and `packets/test/`; the old `main/` layer was removed while
preserving case membership. Small or incremental selections belong to experiment
configuration, whose subset/reuse interface remains to be implemented.

The remaining end-to-end interface work is: support configured experiment
selection and continuation; review/select silver targets and format SFT pairs; implement
training separately; serve chosen checkpoints; run comparative translation; reconstruct
selected saved outputs and evaluate/compare them. Existing translation configuration
and reconstruction judging do not yet implement that entire workflow. See
[current data preparation](DATA_PREPARATION.md#current-theft-collection).

Holdout checkpoint, 10 November: `scripts/select_holdouts.py` with
`configs/data_preparation/theft_holdouts.json` selected 100 active validation and 100
active test cases using seed 42. Each original 221-case role now has selected/remainder
packet folders (100/121), without copies or reassignment. Training remains 1,766 cases.
Full split CSVs are retained alongside `validation_100.csv`, `test_100.csv` and remainder
lists. The comparison template selects `test_100.csv`. See the run log for the actual
command. This is preparation execution, not model evaluation.

Comparison checkpoint, 9 November: `scripts/run_comparison.py` selects `direct`,
`staged` or both using `configs/comparisons/theft_translation.json` and one shared
experiment template. Model settings remain in that template. Concrete conditions
reuse the normal runner and are saved under `runs/comparisons/<run_id>/` with an
execution summary. This launcher has source inspection only; model connection
selection, experiment-time subsets, continuation and semantic comparison remain
pending. [EXPERIMENT_RUN_LOG.md](EXPERIMENT_RUN_LOG.md) separates actual preparation
commands from future comparison commands.

Current translation checkpoint: staged v0.19 is a focused instruction/naming revision:
inspect every unpacking slot for hidden predications, retain scope, and prefix new
event references ev_. Verbalizer v0.8 reads that hint without deriving content from IDs.
Existing IDs, five calls, intermediate shapes, compiler and final SR v0.2 are unchanged.
No new type taxonomy, validation module or correction mechanism. Implementation initially
received source inspection only. The subsequent authorized v0.19 pilot structurally
accepted Sukoharjo and rejected Bondowoso's selanjutnya -> null. The inspected output
still omits substantive source content. No further fixes, reruns, separate tests,
reconstruction or judge followed. See runs/development/v19t2di_none/review.md for limits.

Previous translation checkpoint: staged v0.18 presents source and units together per
element, retains dependent and cross-unit connections during division/unpacking,
and moves tree-to-SPO/group serialization to code. The fifth model call completes
only pending labels. No new pipeline stage or input packet format is introduced.
Eight fictional chains are aligned. Implementation has source inspection only;
no tests, compilation, fixtures or model calls. Meaning preservation remains unverified.

Previous translation checkpoint: staged v0.17.1 distinguishes portable provider shape
constraints from complete local syntax checks and clarifies
property-AND grouping without adding forms or model calls. Unpacking and encoding
instructions are shorter, seven demonstrations remain, and the same two-case DeepInfra
configuration with 131,072 output tokens is used for the authorized two-case rerun.
The first v0.17 request failed because DeepInfra does not support propertyNames;
v0.17.1 keeps that naming rule local, along with nonblank text, unique group members
and connector-target rules. No separate automated tests were run. Syntax validation
does not establish source faithfulness.

Previous translation checkpoint, 4 November: staged v0.16 retains connectors while
unpacking and supports full-content conjunctions and same-section content refs.
Encoding checks preservation of tree edges and conjunction coverage. Seven fictional
chains are aligned, and the 131,072-token standard DeepInfra/non-reasoning config is
prepared, not executed. No tests, compilation, fixtures, prompt execution or model calls
accompanied this increment. Natural-language faithfulness still needs semantic review.

Previous translation checkpoint: staged v0.15 keeps five separate calls: inventory,
references, division, unpacking and SPO encoding; code assembles final SR v0.2.
Division descriptions/source excerpts stay fixed. Unpacking builds recursive property
trees with readable IDs, edges and optional notes; encoding completes declarations.
Its later Morph and DeepInfra pilots remain retained development evidence;
see their run reviews for partial failures, structural completion and accounting limits.
The older v0.13/v0.14 pilots remain historical evidence, not v0.15 results. Versioned
development packets include unsur 1 in all six cases. See the
[current handoffs](TRANSLATION_PIPELINE_REALIZATION.md#current-five-step-pipeline).
No tests, compilation, fixture or model calls accompanied this v0.15 implementation.

Previous checkpoint, 2 November: staged v0.9 had two semantic calls,
reference resolution and nested decomposition already containing SPOs/groups. Code
collects the result into unchanged SR v0.2; no third graph-model call is made. This
increment has source review only, without tests, compilation or model calls. See the
[current handoffs](TRANSLATION_PIPELINE_REALIZATION.md#current-implementation-nested-spo-decomposition-v09).
The earlier experiment, data and serving plans below retain their own status.

## Step 1: Data pools and splits

The main experiment compares methods for translating Indonesian judicial reasoning
from natural language (NL) into the symbolic representation (SR). The methods need
the same held-out NL inputs, while the small model may also need generated SR examples
for fine-tuning.

### The three data collections

```text
Data collections (peers)
├─ NL packet pool
│  ├─ Train
│  ├─ Validation
│  └─ Test
├─ Silver SR pool
│  ├─ Train       ← generated from train NL packets
│  └─ Validation  ← generated from validation NL packets
└─ Development cases and hand-authored examples
```

The **NL packet pool** contains the prepared translation inputs. It is split by case
into train, validation, and test. All translation methods receive the same test packets
for the final comparison.

The **silver SR pool** is a separate, peer collection containing SR outputs generated
for the NL train and validation splits. It does not duplicate the packet text; each SR
record links to its source packet and records how it was generated. Silver SR is intended
to support small-model fine-tuning and its validation. The test split has no silver SR
labels, so test outputs are assessed against their NL sources using the experiment's
evaluation procedure.

**Development cases** are separate from both pools. They are used to develop prompts,
inspect intermediate pipeline results, and diagnose errors. Hand-authored SR examples
used in prompts also belong to development material, not to the silver pool or final
test set.

Cases must be assigned as a whole to one split or role. Splitting different passages or
elements from the same case across train, validation, and test could leak names, facts,
or reasoning patterns into the evaluation set.

### From XML to an eligible NL packet

The planned input-preparation flow is:

```text
Raw XML
  → audit source conditions and preserve the supplied XML
  → select reasoning sections with a replaceable sectionizer
  → save sectionizer results, including candidate packets and reports
  → filter and export eligible candidate packets
  → assign the case to development or an experiment split
```

The sectionizer is a replaceable choice. The existing rule-based and Luna approaches,
and possible future approaches should feed the same review, filtering,
and packet-building boundary. A failed, skipped, or review-needed result must retain
its status and reason; it must not silently become an eligible packet.

The packet JSON is the handoff to the translation system. It preserves the selected
source passages and their source links so that generated SR can be traced back to the
judicial text.

Text normalization is not currently an implemented preparation stage. If adopted later,
it must retain its source mapping and a separate derivative rather than replacing the
XML against which existing coordinates were selected.

### Keep sectionizer outputs separate from the NL pool

The active named Luna batches now retain their results in the relocated
`data_preparation/codex_luna_sectionizer/outputs/` location. Its saved requests,
selections, candidate packets, reports, and failed or skipped outcomes remain the
evidence for that preparation run.

A separate filtering/export script, `scripts/export_nl_packets.ps1`, now reads these
results, applies an explicit policy, and copies eligible packet JSON files into the
NL packet pool. It records preparation references and inclusion/exclusion reasons.
Export does not relocate or delete original sectionizer results. The script has
source inspection only; it has not been executed during this refactor.

The export boundary should also support results from other sectionizers. Successful
execution or mechanical export alone does not establish content correctness; the
content-review policy remains an open design choice.

### Roles of existing material

The manually prepared packets are useful development inputs. Manually authored or
reviewed SR examples may help explain the target format or provide prompt examples.
XML-derived packets are candidates for assignment to the NL pool. These roles must be
recorded separately so that development examples do not enter training or final
evaluation by accident.

### Agreed boundaries and open details

- The NL packet pool and silver SR pool are separate peer collections; silver SR links
  to NL packets by stable identifiers rather than copying their text.
- The NL pool has train, validation, and test splits. The silver SR pool has train and
  validation splits only.
- Development cases and prompt examples remain outside those experiment splits.
- Luna sectionizer results remain in their existing output location. A separate
  filtering/export script populates the NL pool while preserving original results.
- The final test inputs are shared across compared translation methods and have no
  silver SR labels.
- The implemented export policy requires accepted supplied review decisions by default;
  an explicit `allow_pending` override retains pending-review status. Review workload,
  final dataset acceptance, split sizes, silver settings and evaluation remain open.

### Data-preparation scope for the refactor

This part owns the workflow from supplied XML to a selected, source-linked NL packet
collection with recorded dataset membership. SR generation begins after that boundary.
The map below distinguishes implemented preparation code from unexecuted dataset
allocation. Root-level preparation folders and `deprecated/` were approved and created.
The implementation has source inspection only; no automated tests or new pipeline runs
were performed. See [DATA_PREPARATION.md](DATA_PREPARATION.md) for the current entry points.

```text
Supplied XML
  -> source inventory
  -> collection batches
  -> section selection and deterministic packet construction
  -> eligibility filtering and export
  -> development / train / validation / test membership
  -> translation
```

Each stage saves its result so that a later decision can be changed without repeating
earlier extraction. For example, selecting only Pasal 362 should reuse saved article
analyses instead of requiring another Luna run.

### Existing implementation and the missing pieces

| Stage | Current implementation | Saved result or next addition |
| --- | --- | --- |
| Inventory | `data_preparation/audit.py`, launched by `scripts/audit_xml.ps1`, reads XML, hashes it, and records metadata, section conditions, damage markers and duplicate indicators. | `xml_quality.csv`, `section_quality.csv`, `summary.json` and `run.json` under the unchanged audit baseline. This inventories supplied XML; it does not rewrite or clean its text. |
| Collection planning | `data_preparation/collection.py`, launched by `scripts/make_sectionizer_batches.ps1`, reads the audit and produces seeded, nonoverlapping source lists. | Source CSVs and one collection manifest. Current batches contain at most 250 sources: metadata-labelled theft first, proportional other known categories next, unclassified sources last. These are work assignments, not experimental splits. |
| Section selection | The active Luna workflow uses `prompts/coordinator.md`, `prompts/sectionizing.md`, a selection schema, and fresh workers assigned one XML each. | Exact requests and proposed source locations. The retired regex finder and its outputs are under root-level `deprecated/`. |
| Packet construction | `build_packet.py` resolves proposed spans, builds the packet and performs mechanical checks. `progress.py` manages resumable status through the archived batch runtime. | Selection, report, candidate packet, and batch progress. Candidate status does not establish content correctness. |
| Eligibility and export | `data_preparation/export.py`, launched by `scripts/export_nl_packets.ps1`; implemented, not runtime-verified. | Exact packet copies, translation manifest, inclusion/exclusion table and export summary under `data/nl_packets/<dataset_id>/`. |
| Dataset membership | `data_preparation/splits.py`, launched by `scripts/make_dataset_splits.ps1`; implemented with static inspection only. | Selected mixture, stratified train/validation/test CSVs, nested training lists and provenance summary. |

The Luna workspace is `data_preparation/codex_luna_sectionizer/` at the project root.
Manual development packets now live under
`deprecated/data/packets/`, retaining their bytes and earlier scope. They are separate
from corpus sectionization and the exported NL pool.

### The packet is the preparation output

Keep the current packet interface during this refactor:

- `packet_id`, `case_id`, and `case_label` identify the prepared record and case.
- `source` links to the preserved XML and its byte fingerprint.
- `passages` contains exact translation-target slices; `context` contains supporting
  setup, with separate IDs and exact coordinates.
- `analyses` indexes each examined article/charge and its element discussions through
  passage/context IDs. It references existing text rather than repeating it.
- `selection` records the preparation method, outer bounds and notes.

The Luna scope includes complete element discussions, including Ad 1, and substantive
reasoning outside individual elements. Routine introductions become context. The final
overall conclusion is excluded. Same-line boundaries use character columns; no stage
should rewrite the XML to manufacture paragraph boundaries.

An article analysis may contain several statutory references or reasoning that adopts
earlier findings without new element discussions. Keep those source structures rather
than forcing every case into a fixed number of articles or elements. Direct translation
consumes passage/context IDs and text. Staged v0.4 also consumes the prepared `analyses`
index and carries article/element membership through its calls. This later translation
change leaves upstream packet preparation unchanged; older manual development inputs
have separate structured copies. V0.4 has source inspection only, without tests or calls.

### Filtering: decide which prepared records to use

Filtering has two responsibilities: determine whether a candidate meets the chosen
preparation policy, then determine whether it belongs in a particular research scope.
Both decisions must be recorded with reasons.

The initial implementation checks frozen batch membership and code fingerprints,
successful report/packet agreement, source bytes and slices, development exclusions,
supplied review decisions, and optional exact article labels. Its default policy is
`configs/data_preparation/export.json`. It copies whole packets and does not create
article-specific derivatives or infer normalized legal classifications.

For preparation eligibility, require a packet, a mechanically successful report and
matching source slices. Failed, skipped, incomplete and unstarted attempts are not
exported. Content-review status is a separate condition: the researcher must choose
and record the review policy before a final export. Pending review must remain visible;
neither a successful builder nor a second model automatically certifies completeness.
Missing XML tags or `_unk_` markers are observations, not automatic exclusion rules.
Any threshold on source damage needs an explicit policy and reported exclusions.

For research scope, distinguish supplied offence metadata from examined legal basis:

| Requested scope | Selection basis |
| --- | --- |
| Metadata-labelled theft | Audit `meta_sub_klasifikasi`; useful for scheduling, with its reliability limitation recorded. |
| Cases with an examined Pasal 362 KUHP analysis | The prepared `analyses` entries and their linked reasoning, subject to the content-review policy. A citation somewhere in the XML is insufficient. |
| Cases examining only Pasal 362 KUHP | The same evidence, plus an explicit definition of how additional examined articles and joint citations affect inclusion. |

Retain the worker's original article labels. Any normalized article identifiers used
for filtering should be derived metadata with a recorded rule; do not classify by
the number `362` alone. A whole-case export keeps the existing packet unchanged.
If a later experiment selects only one analysis or omits Ad 1, create a separately
identified derivative with links to its parent packet, selected passage IDs and
necessary context. Do not silently discard other analyses from the canonical packet.

The export table should identify the source XML, packet, sectionizer batch/report,
mechanical status, review status, inclusion decision and reason. Exported packets retain
working source links; copying a packet must not break its snapshot reference. Where
multiple preparation attempts exist for one source, select one explicitly and record
the choice instead of silently using whichever file is found last.

### Splitting: decide the experimental role of each case

Collection batches such as `theft_001` are processing queues. They do not become train,
validation or test simply because they were processed earlier or by a particular model.
Assign roles after selecting the intended NL collection and before generating silver SR
or tuning translation on held-out inputs.

Keep every article, element and packet derivative from one judgment in the same role.
Identify duplicate sources and repeated judgments before allocation; use the audit's
duplicate indicators as leads rather than assuming different filenames guarantee
independence. Record how uncertain duplicate identities are resolved or excluded.

Known development exposure is consolidated in
`configs/data_preparation/development_sources.csv`: 163 distinct sources from manual
manifests, the archived 79-source inspection list and the development sectionizer CSVs.
The current corpus collection manifest records no exclusions; existing assignments are
unchanged. The default exporter now excludes those sources. This conservative choice
includes sectionizer development cases; any revision must be explicit before splitting.

The implemented allocator saves seed, effective settings, reference audit and code
fingerprints, exact membership, and actual per-category split counts. Defaults are
editable: seed 42 and train/validation/test 80/10/10. Stratification uses supplied audit
categories in the selected mixture. Whole-judgment IDs and identical source bytes must
be unique in the input pool. Counts are rounded to exact overall role sizes; small
categories cannot always appear in all roles. New membership versions use new split IDs;
existing IDs cannot be overwritten. No actual split has been run.

### Selected mixtures and smaller training experiments

Export v1.1 joins source identities and hashes to audit category metadata. Pool manifests
and `index.csv` retain category and theft/other-known/unknown group fields without
altering packet JSON. Reference weights come from parsed sources in the audited corpus;
available counts come from exported packets after exclusions. The source metadata is
not upgraded to a verified legal classification.

| Selection mode | Behavior |
| --- | --- |
| `theft_only` | All eligible theft cases or a chosen base count. |
| `theft_plus_other` | Preserve the chosen theft base. Allocate a requested extra budget proportionally among non-theft categories; theft has no proportional quota. |
| `all` | Keep all eligible cases in the known/unknown scope. |
| `proportional` | Allocate the whole selected dataset according to the reference shares, including theft; downsample abundant categories as needed. |

Unknown classification is opt-in. Reference shares are normalized over the relevant
scope, excluding theft for the extra-case budget. Thus a 50% narcotics reference share
means 50 of 100 extra cases in the base-plus mode, or half of the total selected data
in whole-dataset proportional mode. Quotas use largest remainders; draws are seeded,
without replacement and based on stable input ordering. Shortages either fail explicitly
or shrink the requested total without substituting another category. An omitted total
in proportional mode chooses the largest feasible rounded allocation.

The command stratifies train/validation/test after selecting the mixture. Membership
is saved as CSV lists referencing existing packets, not new packet folders. Smaller
training sets are configurable counts or percentages, using nested prefixes of a fixed
seeded category-interleaved training order. No sizes such as 100 or 500 are hardcoded;
the default subset list is empty. Validation and test remain unchanged when only
training-size settings vary. A remainder CSV excludes the largest requested subset.

The batch runner and packet checker accept single-split CSV lists through `read_manifest()`;
the mixed membership table is rejected as a model input. Batch records save selection
path/hash and role. Existing JSON manifests remain supported. No translation prompts,
representation semantics or model-call procedure were changed for this input support.

Composition changes produce separate plans; cross-plan holdout coordination is not
automatic. Use one fixed validation/test plan within a model or training-size comparison.
Silver generation consumes the chosen train/validation lists; no silver SR or training
run was generated by this implementation. See [DATA_PREPARATION.md](DATA_PREPARATION.md)
for flags, defaults, integer-rounding limits and file responsibilities.

### Implemented code and folder cleanup

Reusable preparation code, editable configuration and saved data are now separated:

```text
data_preparation/                 audit, XML reader, collection planning and export code
  paths.py                       known historical-path resolution
  outputs/xml_audit/              retained audit baseline
  codex_luna_sectionizer/         Luna helpers, prompts, batches, snapshots and outputs
configs/data_preparation/         editable preparation policies and settings
scripts/                         PowerShell preparation launchers and other entry points
data/
  nl_packets/<dataset_id>/        created on export; packets, manifest, decisions and summary
deprecated/                      retired finder, old pilots and manual development data
```

Executing dataset allocation and creating the peer silver SR collection remain later work. The NL
collection needs one packet store and membership manifests; separate packet copies per
split are unnecessary. Executable worker instructions stay with their sectionizer.

`Source` and `read_source` were extracted into `data_preparation/xml_source.py`. New
Luna builders freeze that reader; runtime 1.3 can also load older archives containing
`reasoning_candidates.py` without live regex code. Shared packet verification remains
in `spo_legal.packets`, using `data_preparation/paths.py` to locate moved historical
snapshots and Luna artifacts while retaining old packet bytes.

Named Luna batches, code ZIPs and shared snapshots moved together to the new workspace.
Their contents are preserved, as are audit baseline contents. `batch.py` and `progress.py`
remain separate. Coordinator revision 1.5 changes paths; the extraction guide is unchanged.
The 11 unstarted `other_001` requests received new paths, with original requests and
fingerprints saved in one batch-level ZIP. All completed requests and case artifacts,
progress CSVs, metadata and original code archives retained their bytes.
The retired finder work, timestamped Luna pilots, manual examples and development CSVs
were moved to `deprecated/` as approved. Their original requests, reports, packets and
source bytes were retained; manual manifests were updated to locate archived packets.
Historical documents retain original path references; `deprecated/README.md` supplies
the relocation map. Translation run evidence has not moved.

The current milestone includes code separation, archived development material, audit-backed
export metadata, seeded mixture selection, stratified splitting and training-list support.
Next: choose the export review policy and actual selection/split settings before execution.
No dataset acceptance, split allocation, new audit, export execution or model run was
performed during implementation. Automated tests remain deferred at the user's request.

## Step 2: Run records

Data pools contain reusable research inputs and labels. Run records preserve how an
execution produced its results: settings, requests, responses, intermediate outputs,
corrections, failures, and usage. A result selected for a data pool links back to its
generation run.

### Organization by purpose

The agreed high-level layout is:

```text
runs/
├─ development/<experiment_id>/
├─ silver_generation/<batch_id>/
├─ training/<training_run_id>/
└─ comparison/<experiment_id>/
```

| Category | Responsibility |
| --- | --- |
| Development | Prompt iterations, direct/staged trials, debugging, and exploratory runs. |
| Silver generation | Executions producing candidate SR labels for NL train and validation packets. |
| Training | Fine-tuning configuration, logs, metrics, and model/checkpoint references. |
| Comparison | Formal experiment conditions, generated outputs, and their evaluation. |

Sectionizer results keep their existing preparation output location described in
Step 1. They do not need to be moved into this run layout.

Silver generation retains its complete execution record under `runs/`. A separate
selection/export step places chosen SR labels in the silver SR pool with references
to their generation records. Exporting a label does not replace or relocate its run.

### Comparison experiments

Each comparison experiment records one shared packet list and the settings for each
condition. The agreed target layout is:

```text
runs/comparison/<experiment_id>/
├─ experiment.json
├─ packets.json
├─ summary.json
└─ conditions/
   ├─ large_model_direct/cases/<packet_id>/<run_id>/
   ├─ small_model_base/cases/<packet_id>/<run_id>/
   └─ small_model_finetuned/cases/<packet_id>/<run_id>/
```

These condition names are examples; the actual experimental comparisons remain open.
The same held-out NL packets are supplied to every condition in a comparison.

Development and silver-generation batches use the same experiment-level files and a
direct `cases/<packet_id>/<run_id>/` subtree, without the condition level. Training
records follow the training package's responsibilities in Step 6 rather than being
forced into a translation-case layout.

| Record | Responsibility |
| --- | --- |
| `experiment.json` | Effective settings after defaults and overrides are resolved, including the selected procedures, connections and generation settings. Exclude credential values. |
| `packets.json` | Exact ordered input selection, packet/case IDs, packet fingerprints, source locations and declared dataset roles. Preserve selection provenance, including the supplied manifest fingerprint. |
| `summary.json` | Progress, case/condition outcomes, links to individual runs, unstarted inputs and aggregate usage. |
| `cases/<packet_id>/<run_id>/run.json` | The individual execution's effective settings, stage outcomes, artifact links, model identity and usage. |

The experiment record provides shared settings; each case record must still identify
its effective execution, including any stage-specific settings and the actual model
reported by the adapter. An output destination does not determine dataset membership.
Explicit reruns receive new run IDs and retain earlier attempts.

### Individual executions and later evaluation

Layout v7 retains inputs, translation (with optional corrections), reconstruction,
evaluation and final outputs in order. Only reached stages produce artifact folders:

```text
<run_id>/
├─ run.json
├─ failure.json                  when execution fails
├─ 01_inputs/
├─ 02_translation/
│  └─ corrections/               when enabled and attempted
├─ 03_reconstruction/            when requested and reached
├─ 04_evaluation/                when requested and reached
└─ 05_final/                     available accepted results
```

Within translation, the target is a consistent recorded-call structure for direct
and staged procedures:

```text
02_translation/
├─ input.json
├─ 01_direct/                    direct method only
│  └─ common call artifacts
├─ 01_references/                staged method only
│  ├─ common call artifacts
│  └─ resolved.json / replacements.json
├─ 02_decomposition/             staged method only
│  ├─ common call artifacts
│  └─ source_links.json / tree.json
├─ 03_assembly/                  staged method only, deterministic code
│  └─ mappings.json / validation.json
├─ representation.json           assembled initial SR
└─ validation.json               shared final-SR structural checks
```

Common call artifacts cover `input.json`, `system.txt`, `user.txt`, `request.json`,
`response.txt`, `output.json`, `validation.json` and `metadata.json` where applicable.
The raw response is retained even when it cannot be parsed; parsed output and checks
appear only when reached. Step-specific derived artifacts distinguish model output
from code-derived handoffs. Metadata retains effective generation settings, finish
reason, timing, usage and failures. Partial responses and retry evidence must survive;
the exact attempt sublayout remains to be settled during implementation.

This is the target for new runs. The current direct call stores its files directly
under `02_translation/`; the target introduces `01_direct/`. Current staged recording
already has two model directories and one deterministic assembly directory. Review redundant inspection files such as
the combined `prompt.txt` during implementation; its removal is not yet a decision.
Do not generate per-run README files. Historical run contents and paths are preserved.

Evaluation must be able to consume an already generated SR without repeating
translation. Its results reference the original run and preserve that run's outputs.
This permits later evaluation or comparison of evaluation procedures without paying
for another translation.

Statuses distinguish execution completion, structural acceptance, and semantic review.
Successful execution or structurally accepted SR alone is not a quality finding.

This section records the agreed target, updated on 28 October 2026. It does not claim
that experiment routing or the new common direct-call layout is implemented. The
current layout is documented in [../runs/README.md](../runs/README.md). No run migration,
cleanup, training run or model call was performed by this documentation update.

## Step 3: Scripts and reusable processing

Scripts and CLI commands are entry points for research tasks. Reusable processing
belongs in the relevant modules so that different commands can call the same
capability. The existing `scripts/run_batch.py`, which delegates to `spo_legal.execution.runners.batch`,
already follows this pattern.

The required operations are:

| Operation | Input | Output |
| --- | --- | --- |
| Export NL packets | Sectionizer results and filtering policy | Eligible NL packets and an inclusion/exclusion report. |
| Assign splits | Packet collection and split settings | Recorded train/validation/test membership. |
| Run translation | Packet list, translation system, and model settings | Translation run records. |
| Prepare training data | Matching NL packets and silver SR | Training-ready examples. |
| Run fine-tuning | Training examples and training configuration | Models/checkpoints, logs, and metrics. |
| Run a comparison | Shared test packets and condition configurations | Runs for each condition. |
| Evaluate saved results | Source packets and existing SR outputs | Evaluation records and comparison results. |

These are responsibilities, not finalized script filenames. They may be exposed as
separate scripts or CLI subcommands.

Silver generation and formal comparison reuse the same translation runner, with
different packet lists, settings, and output destinations. A comparison launcher
iterates over condition configurations; the selected translation system owns the
packet-to-SR procedure.

Training-data preparation joins NL packets and silver SR by packet ID. A training
framework may require combined NL/SR examples; these are derived training artifacts.
The canonical NL packet pool and silver SR pool remain separate.

The agreed responsibility boundaries are:

- Data-preparation modules own filtering, export, and dataset splits.
- `spo_legal` owns translation, model inference, reconstruction, and evaluation.
- Training modules outside `spo_legal` own training-data formatting and fine-tuning.
- `scripts/` supplies entry points that launch those capabilities.

The preparation package and entry points described in Step 1 are now implemented with
source inspection only. Names/interfaces for the remaining operations are still open.
No training or comparison implementation was added by this preparation refactor.
Automated tests remain deferred at the user's request.

## Step 4: Documentation organization

Keep `README.md` as the project entry point and `AGENTS.md` as contributor/agent
instructions at the project root. Project-level explanatory documents now live in
`docs/`. The 28 October documentation cleanup moved the six existing root guides,
rebased their relative links, and updated README and contributor reading paths.

```text
README.md
AGENTS.md
docs/
  EXPERIMENT_SYSTEM_PLAN.md
  PLAN.md
  DATA_PREPARATION.md
  SYMBOLIC_REPRESENTATION.md
  TRANSLATION_PIPELINE_DESIGN.md
  TRANSLATION_PIPELINE_REALIZATION.md
  PROMPTING.md
  CODEBASE.md
```

Commands documented in these guides use the project root as their working directory.
Existing research decisions, implementation notes and retained evidence remain in
their respective guides; document consolidation is a separate editorial decision.

| Document role | Responsibility |
| --- | --- |
| README | Objective, getting started, and links to further reading. |
| Experiment system plan | How data preparation, inference, training, and comparison fit together. |
| Research plan | Objectives, research questions, phases, and experimental choices. |
| SR guide | Representation semantics, constructs, and examples. |
| Translation design | Packet-to-SR procedure and intermediate inputs/outputs. |
| Codebase guide | Implementation locations and responsibility boundaries. |
| Prompting guide | Active prompts, their inputs, and their relation to the design. |

Review overlapping documents during the refactor. Keep translation design and
realization separate only if they clearly explain method and implementation;
otherwise merge overlapping material. Exact filenames and consolidation remain open.

Executable prompt templates stay beside the code that loads them. Run reviews stay
with run evidence. Component-specific instructions can remain with their component.
The move to `docs/` applies to project-level explanatory documents.

Documents distinguish implemented behavior, agreed design, and open decisions so that
proposed capabilities are not presented as available functionality.

## Step 5: Shared inference framework and model serving

`spo_legal` provides the shared inference and experiment workflow. Configuration
selects the translation procedure, model for each stage, generation settings, and
requested operations. Model training remains outside this package.

### Separate procedure, model communication, and serving

```text
Experiment configuration + selected packets
  → shared execution
  → translation / correction / reconstruction / evaluation
  → model selected for the stage
  → shared model interface
      ├─ provider-specific adapter → external API
      └─ chat-endpoint adapter → compatible model endpoint
                                   ↑
                             model serving
```

Each procedure builds its prompts and interprets its results. An adapter communicates
with a provider or endpoint and returns a consistent completion record. Serving loads
model weights, applies deployment settings, exposes an endpoint, and supervises the
model process. Starting a server does not itself execute a translation experiment.

The immediate chat-endpoint use is locally served small models. Its boundary is the
supported request/response protocol, not model size: a compatible larger model or
external endpoint can use the same adapter. Gemini is one provider-specific adapter;
other APIs can have their own adapters without changing the translation procedure.
Protocol compatibility does not imply identical generation controls or capabilities.

### Configuration responsibilities

| Configuration | Owns |
| --- | --- |
| Serving | Checkpoint or base-plus-LoRA identity, backend, precision, context capacity, memory settings, endpoint binding, and model-family templates/parsers. |
| Experiment | Packet list, translation system, prompt style, stage models, thinking/sampling/output allowances, correction policy, and requested evaluation. |
| Connection | Provider or endpoint address, served model name, credential reference, and request policy. |

Editable configurations belong under project-level `configs/`; package code owns
their loading and validation. Record effective settings and model/checkpoint identity
with the run, excluding credentials. Unsupported controls need an explicit outcome
rather than being silently ignored.

The agreed configuration locations are:

```text
configs/
├─ experiments/                  packet selection, procedures and stage settings
├─ connections/                  provider/endpoint and credential references
├─ serving/                      deployment settings owned by the serving work
└─ data_preparation/             existing preparation policies
```

Experiments reference named connections. Resolve defaults and explicit overrides once,
then preserve effective settings in the run record. Configuration files use JSON; the
exact fields and override rules are part of the implementation work. Connection and
serving settings remain separate so an experiment can use an already available remote
endpoint without local process supervision. Generation controls belong to experiment
settings, including per-stage overrides when supported.

Allow different providers/models per stage. For example, translation and correction
may use a served Qwen model while reconstruction uses Gemini. A staged translation
system can later select models for its constituent steps as well.

### Agreed package and file responsibilities

```text
spo_legal/
├─ __main__.py                   CLI entry point
├─ packets.py                    prepared-packet input boundary
├─ execution/
│  ├─ configuration.py           load, validate and resolve experiment settings
│  ├─ experiment.py              launch one configured experiment
│  ├─ case.py                    coordinate one packet or supplied SR
│  ├─ batch.py                   execute a packet list and aggregate outcomes
│  ├─ comparison.py              execute direct/staged conditions from a shared template
│  ├─ calls.py                   select stage models and record generation
│  ├─ recording.py               artifact writing and execution metadata
│  ├─ layout.py                  deterministic output paths
│  └─ usage.py                   aggregate adapter-normalized token counters
├─ translation/
│  ├─ contracts.py               method interface and execution services
│  ├─ registry.py                select an implemented method
│  ├─ direct/                    procedure, prompt compiler and examples
│  └─ staged/                    procedure, stage checks, prompts and examples
├─ correction/
│  ├─ procedure.py               optional correction workflow
│  └─ ...                        existing prompts and restricted-edit handling
├─ reconstruction/
│  ├─ procedure.py               reconstruct a supplied SR
│  └─ ...                        prompt compiler and templates
├─ representation/
│  └─ schema.py                  SR parsing and structural validation
├─ models/
│  ├─ contracts.py               shared model requests and completion results
│  ├─ runtime.py                 construct/select model connections
│  └─ adapters/                  Gemini and later compatible-endpoint adapters
├─ evaluation/                   later: assess saved results
├─ serving/                      model acquisition, deployment and supervision
└─ prompts/                      shared prompt-building utilities
```

This is an agreed target rather than the current filesystem. Add modules when their
responsibilities are implemented; empty comparison/evaluation frameworks are not a
prerequisite. Shared helpers move only where they have a clear owner. Keep errors and
diagnostics with clear callers rather than creating a miscellaneous utility package.

### Execution ownership and control flow

Before the execution extraction, `pipeline.py:execute()` combined option resolution, runtime construction,
run recording, model calls, final-SR checks, the correction loop and reconstruction.
The refactor separates these responsibilities while retaining the selected methods:

| Owner | Responsibility |
| --- | --- |
| Case runner | Coordinate selected operations, final-SR structural acceptance and final results for one packet or supplied SR. |
| Translation method | Choose and interpret its own steps. Staged owns reference, decomposition and graph handoffs and their dependency checks. |
| Recorded model calls | Resolve the stage's model connection, prepare/execute its request and pass completion evidence to the recorder. |
| Run recorder/layout | Write artifacts and execution status at deterministic locations. Do not interpret judicial meaning. |
| Correction procedure | Own correction eligibility, bounded attempts, restricted-edit application and preservation checks, using shared calls and recording. |
| Reconstruction procedure | Reconstruct a newly accepted or previously saved SR through the same model/recording boundary. |
| Batch runner | Iterate the recorded input selection, retain unstarted cases and aggregate outcomes/usage under the selected failure policy. |

A failed intermediate dependency stops that packet. Whether execution proceeds to the
next packet is a separate batch policy. Initial staged execution keeps correction off;
this refactor does not add intermediate correction, a judge or a direct fallback.

Extract existing `artifacts.py` into `artifacts/layout.py`, `usage.py` into
`execution/reports/usage.py`, the reusable batch loop into `execution/runners/batch.py`, and SR parsing
and validation from `schema.py` into `representation/schema.py`. Update active imports
and entry points together. Compatibility shims are warranted only for actual callers;
preserved historical requests, code snapshots and run outputs are not rewritten.

The earlier standalone small-model runner and its direct-only prompt exporter are
archived after integration. Current translation builds prompts through the selected
procedure and shared execution. Checkpoint downloads and server start/stop belong
with serving. Formal model comparisons use the shared experiment route.

### Integration work identified during source inspection

The discussion baseline has a model-runtime interface and Gemini integration, but
selects one provider per run. The shared model request exposes temperature and a
configurable output-token ceiling (added for staged v0.4), while
the Qwen profile separately combines serving and additional generation settings.
The artifact helper includes the two staged model steps (references, decomposition)
and deterministic assembly. The old graph directory remains a historical layout key.
Additional procedures will need explicit
recording support rather than assuming arbitrary stage names already work.

The initial integration milestone is running the existing direct procedure through
either Gemini or the served Qwen endpoint using the normal runner. This requires
the endpoint adapter, suitable generation/request settings, and consistent recording.
Subsequent work extends per-stage selection and reorganizes modules incrementally.

The current Qwen client assumes an authenticated loopback server and same-host
supervision records. A general endpoint adapter must separate HTTP completion from
local process supervision. Experiments may execute on the serving host or use an
explicitly configured connection such as a tunnel. Live endpoint readiness was not
verified during this design discussion.

Fine-tuning exports a checkpoint, or a base-model-plus-adapter reference, that serving
can load. It then becomes available to the same inference and comparison workflow.
Training and serving dependencies should not be required just to call an external API.

The initial design discussion performed no inference refactor, deployment or model
call. The later execution extraction is recorded below; preparation work is recorded
in Step 1.

### Implementation sequence agreed on 28 October 2026

The structure is sufficiently defined to start incremental implementation. Detailed
configuration fields and call/attempt recording are finalized with the corresponding
implementation item rather than requiring a second broad architecture discussion.

1. Extract shared execution and recording, including layout and usage ownership;
   separate the existing correction and reconstruction procedures and update active
   callers. Preserve the selected translation methods and their prompt semantics.
2. Introduce experiment/connection configuration and effective-setting resolution,
   then connect the agreed new-run layout and stage-specific model selection. Record
   input provenance and declared dataset roles rather than inferring them from paths.
3. Complete the shared model-interface handoff for the separate SLM integration:
   configurable connections, supported generation controls, completion/partial-output
   evidence and model identity. That work owns the endpoint adapter and serving moves.
4. Add silver-generation orchestration/export, condition comparisons and saved-result
   evaluation as separately scoped workflows over this foundation. Training remains
   outside `spo_legal` and deferred under Step 6.

Each approved implementation item includes relevant documentation updates and a short
explanation of changed files. Tests, serving changes and live verification remain
separately requested operations.

### Implemented execution extraction, 28 October 2026

The first increment is implemented with source inspection only:

- `execution/runners/case.py` coordinates one packet or supplied SR using the existing
  selection, generation, acceptance and failure boundaries.
- `models/calls.py` supplies recorded model generation through the current injected
  `ModelRuntime`; `recording.py` retains artifacts, metadata and structural reports.
- `artifacts/layout.py` and `usage.py` contain the existing deterministic layout and
  normalized usage aggregation.
- `execution/runners/batch.py` exposes a reusable `execute_batch()` returning `BatchResult`,
  plus a CLI wrapper. It accepts an explicit project root and optional progress callback,
  preserving current JSON/CSV selection provenance, stop policy and unstarted inputs.
- `correction/procedure.py` owns bounded reference repair and preservation checks;
  `reconstruction/procedure.py` owns source-free SR verbalization. Initial staged
  correction remains disabled.
- Translation methods declare their internal stage names and share a stage-error
  contract. The case runner no longer imports the staged method's implementation.
- Active CLI/script callers, package discovery, the Kaggle helper's layout import and
  bundle inventory, and existing test import/mock targets follow the extracted owners.
  The initial extraction retained root compatibility imports; the follow-up cleanup
  below removes them after migrating active callers.

This increment retains CLI flags, prompt versions and per-run layout v3. It does not
implement `configuration.py`, per-stage providers, the revised experiment/condition/
direct-call layout, comparison/evaluation, or serving changes. The subsequent SR schema
move is recorded below. No historical artifacts were migrated. No tests, compilation, fixture
execution or model calls were run; existing test changes only update imports/mocks.

Next: implement experiment/connection configuration and effective settings, then new-run
routing and stage model selection against the shared execution foundation. The separate
SLM session can use `models/contracts.py` and `models/calls.py` to see the current
boundary; configurable routing and additional generation controls remain pending.

### Implemented root cleanup, 28 October 2026

The root compatibility files `pipeline.py`, `batch.py`, `artifacts.py` and `usage.py`
were removed after inspecting active imports. SR parsing/validation moved to
`representation/schema.py`; package discovery, all current callers and the Kaggle
bundle inventory use the new path. Shared `InputError` imports use `errors.py` directly.
Only `__init__.py`, `__main__.py`, `packets.py`, `errors.py` and `diagnostics.py` remain
as Python files at the package root.

The sectionizer dependency boundary was updated with this move. Builder 0.9.3 snapshots
the new representation package/schema. Frozen runtime 1.3 chooses either the original
`spo_legal.schema` or the new `spo_legal.representation.schema` from the authenticated
archive and creates its private package hierarchy. Older batch code ZIPs, requests,
reports and outputs remain unchanged. This keeps archive compatibility in the loader,
without retaining obsolete modules in the live package root.

This cleanup changes import locations and snapshot dependency paths, not SR semantics,
prompts, selection rules or run layout. Review was source-only. No automated tests,
compilation, model calls, batch initialization, frozen-runtime execution or historical
artifact migration were performed. Configuration and new-run routing remain next.

### Authorized translation verification after cleanup

The later [Bale Bandung direct/staged check](../runs/development/20261028-r1/review.md)
ran one translation-only execution per method with Gemini 3.5 Flash-Lite, few-shot,
temperature 1.0, correction off and no reconstruction. The ceilings were the existing
direct 8,192 and staged 24,576 tokens. Both completed and passed final structural
validation; staged passed references, decomposition and graph. Four calls/attempts
reported 33,152 tokens with no retries, truncation or import/recording failures.

The source review distinguishes this execution success from remaining location and
relationship-decomposition errors. The same prepared packet was supplied, but direct
uses its text projection while staged also consumes prepared article/element membership;
this was not a controlled quality comparison. No code/prompt fixes, automated suite,
batch execution, correction, reconstruction, frozen-runtime loading, serving or further
paid calls were performed for this verification. The remaining configuration/routing
work is unchanged.

### Implemented serving/endpoint increment, 28 October 2026

This records the first integration state. The source/workspace cleanup below
supersedes its temporary compatibility paths and diagnostic entry points.

The separate SLM integration now fits the extracted execution framework:

- `serving/` owns the existing installer, pinned downloads, cached-checkpoint checks,
  supervisor, measurements, ownership checks and status/stop. Its new CLI adds a
  connection export for an owned live ready server. Legacy diagnostic imports/commands
  forward to this owner; the workspace path and historical records remain unchanged.
- Prepared-request export now lives in `execution/prepare_requests.py`; the old
  `small_lm.prepare_requests` module forwards its diagnostic command/API. Formal
  execution constructs prompts directly through the selected translation procedure.
- Deployment-only version-2 profiles live in `configs/serving/`, independently of
  connection examples and experiment generation controls. Qwen 4B/9B BF16 are the
  current deployment scope; acquiring Gemma/SEA-LION does not claim serving support.
- `models/adapters/chat_endpoint/` implements `ModelRuntime` using configured HTTP,
  without local PID checks or GPU dependencies. Declared vLLM tokenization checks
  prompt-plus-output capacity; generic endpoints can explicitly lack this capability.
  Schema/JSON modes are sent as native response-format controls without fallback.
- The neutral request adds optional validated generation controls. Unsupported controls
  are explicit errors; Gemini's existing wire generation and 120-second maximum remain.
  Endpoint request deadlines can be longer. Final content, separate reasoning, usage,
  finish reason, errors and transport/partial evidence use the shared stage records.
- Normal case/batch CLI operations accept `chat_endpoint`, `--connection-config` and
  `--generation-config`, plus the existing procedure/prompt/validation controls. Length
  limits fail the stage before dependent work. One endpoint currently serves every
  model stage; per-stage connection routing/global experiment configuration remain
  the main framework's next increment. Shared experiment resume is not implemented;
  the retained diagnostic runner keeps its explicit resume behavior.

See [the serving guide](../spo_legal/serving/README.md) for responsibilities and commands.
Source inspection, Ruff and syntax/data parsing are the verification scope. No tests,
fixture/prompt execution, installation, deployment, server restart, model generation or
historical output migration were performed for this increment. In particular, the
old Qwen pilot is not evidence that the new adapter/schema path has executed correctly.

### SLM source/workspace cleanup, 28 October 2026

The follow-up cleanup removes the temporary compatibility layer from the active
package. `spo_legal/small_lm/` is archived at `deprecated/small_lm/`, including the
retired Kaggle pilot and standalone request runner. The direct-only diagnostic exporter
is archived there too. The old console script, package-discovery entries and combined
version-1 profile support are removed. Archived source is for inspection, not another
supported execution path; local historical artifacts were retained without regeneration.

Serving's owned local HTTP client now has readiness/metrics responsibilities only.
Generation and streaming are owned by `models/adapters/chat_endpoint/`, and experiment
execution/validation by `execution/`. This removes the duplicate generation transport
and overlapping request-runner route rather than adding more compatibility abstractions.

Runtime data defaults to ignored project `work/serving/`, outside Python source.
The existing DGX account's `work/serving` is a link to its original physical workspace
at `spo_legal/small_lm/inference/work/`. The environment and cache were verified to be
the same filesystem objects through the link. The physical backing directory remains
necessary while that link is used; this is data compatibility, not an installed Python
package or old command compatibility. Virtual-environment launchers, credentials,
weight files, locks and run records were not moved, rewritten or reinstalled.

A read-only DGX inspection on 28 October found the pinned Qwen 4B, Qwen 9B, Gemma E4B
and SEA-LION E2B weight files and required tokenizer/config files complete. This checks
presence and recorded sizes, not cryptographic integrity or serving support for every
family. Qwen can reuse its local cached snapshots; no weight redownload is required.
No GPU model execution, deployment, automated tests or server restart accompanied the
cleanup. The broader experiment resolver/per-stage selection remains the next shared
framework increment.

### Configurable serving concurrency and launch script, 28 October 2026

This increment covers one vLLM instance independently of experiment scheduling.
`scripts/start_model.py` delegates to the serving CLI and accepts `--config`,
`--run-dir`, `--workspace` and `--connection-output`. It runs in the foreground,
uses the selected interpreter/environment and existing pinned cache, and never
installs dependencies, downloads weights or submits translation calls automatically.
The server exports its connection only after model readiness. Its default location
is the launch's `connection.json`; an explicit output path must be fresh. Publication
is atomic and refuses to overwrite another connection, including export races.
Connection export failure is a startup failure and shuts down the owned engine.

Serving profiles now accept configurable `max_num_seqs` rather than requiring 1,
with numeric and batched-token consistency checks. The original single-sequence
profiles are unchanged. `qwen35_4b_bf16_concurrent.json` is an experimental alternative
with two sequences and a 4 GiB explicit KV pool; checkpoint, BF16 precision, context
32,768 and batched-token budget 1,024 remain unchanged. This is not a measured capacity
or speed claim. Resource guards remain. The 4 November extension replaces the
lifetime workspace lock with per-port ownership and serialized model startup.
The same downloaded weights/environment are reused, including the existing DGX
`work/serving` alias; no remote files or services were changed for this increment.

The chat adapter locks lazy credential/client initialization, not generation, and
uses separate HTTP handlers for each call. Streams, partial output and request state
are local to each completion. Callers must isolate stage artifact directories.
Serving status exposes configured capacity, connection path, heartbeat age, queue
counts, cache percent, sampled output throughput, preemptions and device utilization.
Full samples, startup logs and failed launch records remain available.

The handoff to the overall session is the existing `chat_endpoint` connection format.
Experiment execution owns endpoint readiness/model checks before dispatch, bounded
concurrent cases, stage dependency order, failure/interrupt dispatch, batch records
and ETA. It does not launch or stop serving. Changing a connection selects an already
served model, not a request to load weights. The earlier configured launcher supports
concurrency 1; its concurrent scheduler is a separate increment. Multiple instances,
per-stage connections and additional model-family deployment remain later work.

Verification for this serving increment is source/config inspection and lint only.
No automated tests, fixture/smoke runs, compilation, server startup, model calls,
downloads or deployment were performed. The next authorized runtime comparison
should keep workload/generation fixed and compare concurrency 1 versus 2, recording
total time, latency, throughput, memory, queueing/preemption and failures. See the
[serving guide](../spo_legal/serving/README.md) for commands and configuration fields.

### Historical small-model integration handoff (27 October 2026)

This is the pre-integration design context. Its old paths are retained as a relocation
reference; the implementation and cleanup entries above describe the active code.

The overall package structure above is agreed as sufficient for this work. The
end-to-end translation/execution refactor comes first; the small-model integration
will follow its resulting interfaces. This handoff supplies constraints and retained
evidence for that refactor, without authorizing an inference refactor or another run.

The intended operation remains two explicit actions: start a model server from a
serving configuration, then run an experiment against its configured endpoint.
Direct/staged translation, zero/few-shot prompting, and original/fine-tuned weights
use the same experiment route. Changing the translation procedure need not restart
the server. Changing a checkpoint uses the serving workflow; a LoRA deployment records
both the base checkpoint and adapter identity.

#### Existing code to reuse

| Pre-refactor location under `spo_legal/` | Responsibility in the proposed framework |
| --- | --- |
| `models/contracts.py`, `models/adapters/gemini/` | Shared requests/results and the existing external-provider implementation. |
| `small_lm/inference/server.py`, `environment.py`, `resources.py` | Serving: private environment, launch, supervision, resource measurements, and owned-process shutdown. |
| `small_lm/inference/download.py`, `small_lm/download_models.py`, `small_lm/checkpoints.json` | Serving: checkpoint acquisition and pinned download inventories. |
| `small_lm/inference/client.py` | Reusable streaming/response handling; separate endpoint communication from its current local-supervisor assumptions. |
| `small_lm/inference/runner.py`, `small_lm/prepare_requests.py` | Diagnostic request execution and prompt export; formal experiments use shared execution. |
| `small_lm/inference/records.py` | Existing atomic writes, locks, and process identities; retain clear ownership when extracting shared helpers. |

The component guide at
[`archived small_lm/inference/README.md`](../deprecated/small_lm/inference/README.md)
documents the current commands and records. These paths describe the implementation
before the planned moves; they are not a required final layout. The earlier Kaggle
pilot and saved outputs remain historical evidence, not a second formal experiment
framework.

#### Interfaces the refactor should leave available

The model-request interface still needs explicit thinking-mode controls and supported
sampling options. Output allowance is now a neutral request field; request deadlines
remain a run-level setting.
Resolve defaults once and retain the effective request settings. Unsupported options
must be rejected or explicitly reported. Keep provider/model-specific limits scoped
to that connection rather than applying the current Gemini timeout policy globally.

The endpoint adapter accepts a configured address, served model name, and credential
reference. It must be usable independently of local PID files and supervisor identity
checks. Those checks still belong to serving and remain required for stopping owned
processes. The current client also uses vLLM `/metrics` and `/tokenize`; these are
backend-specific capabilities, not requirements to impose on every compatible chat
endpoint. Record token accounting and any unavailable capabilities explicitly.

Each completion preserves final content, returned reasoning separately when available,
finish reason, usage, timing, and failures. Length-limited or interrupted output remains
distinct from normal generation completion, SR structural acceptance, and semantic
review. Preserve incremental output and explicit retry/resume behavior when connecting
the engine to shared recording. An experiment should reference the exact serving launch
and checkpoint identity, not identify its weights solely by a port or mutable alias.

Serving retains its own lifecycle/resource logs; case requests and research outputs
belong to the shared run layout. Reuse the existing guards, private credentials, and
process ownership checks. Resource polling is best-effort protection on a shared host,
not a memory reservation or hard isolation guarantee. External-API execution must not
require installing GPU-serving packages.

#### Model scope and model-specific support

The initial comparison shortlist uses the original BF16 instruction/post-trained
checkpoints:

- `Qwen/Qwen3.5-4B`
- `Qwen/Qwen3.5-9B`
- `google/gemma-4-E4B-it`
- `aisingapore/Gemma-SEA-LION-v4.5-E2B-IT` (original weights, not its GGUF variant)

The existing queue manifest pins the three additional checkpoints. Acquisition is
separate from serving compatibility; this handoff does not assert that those models
have finished downloading or have run successfully. Gemma E2B's original parent model
is optional if a matched comparison of SEA-LION adaptation is later selected.

The 29 October serving extension accepts all four native BF16 checkpoints, with an
explicit family-checked `server.reasoning_parser`: `qwen3` for Qwen and `gemma4` for
Gemma/SEA-LION. Pinned checkpoint templates are reused; both families accept the
existing adapter's `enable_thinking` switch. Cache preflight also checks template
presence and Gemma's supplied generation config. Qwen 9B has no such config at its
pinned revision, so it is not required there. The same vLLM 0.32.0 environment and
cached revisions are reused. Gemma/SEA-LION runtime compatibility on the DGX remains unverified; no server,
experiment or automated test was run for this increment.

New `gemma4_e4b_bf16.json` and `sea_lion45_e2b_bf16.json` serving profiles, shared
`gemma4_thinking.json` / `gemma4_non_thinking.json` generation controls and three
matching direct experiment examples cover the remaining models. The 9B profile now
uses two sequences and a 4 GiB KV pool; the new Gemma profiles use the same capacity.
All retain 32K context and eager execution. These baseline profiles share a port and
are alternate launches. The 4 November dual-model profiles use separate ports. See the
[serving model table and commands](../spo_legal/serving/README.md#select-a-comparison-model).

Backend, environment, precision, cache/context, device, and host paths remain serving settings;
per-request thinking/sampling/output choices remain experiment settings. Begin with
the required models and backend; additional backends are extensions of this boundary.

#### Retained Qwen 4B pilot evidence

On 26 October, the original Qwen 4B checkpoint completed loading and generated the five
development-case responses on the Spark. The request batch is retained on that host
under `spo_legal/small_lm/inference/work/requests/development-five-few-shot/`; its server
records are under `work/servers/qwen-third/`. These are host-local pilot records, not
files assumed present in every checkout. Preserve them when changing the active code.

This was the prepared-message route, using thinking enabled, a 32,768-token context,
and an 8,192-token generation allowance. Shared correction and verbalization were not
run. Read-only inspection afterward applied the existing SR validator:

| Case | Generation outcome | Saved-output inspection |
| --- | --- | --- |
| Bondowoso | Length limit | Truncated JSON. |
| Wonosari | Normal stop | One undeclared reference; source review also found meaning loss. |
| Sukoharjo | Normal stop | Malformed triples, duplicate IDs, and undeclared references. |
| Bale Bandung | Length limit | Truncated JSON. |
| Sidoarjo | Normal stop | Four undeclared references; source review found a reversed search-performer role. |

The batch took about 80 minutes with no recorded request transport failures. About
78% of generated tokens were reasoning; Bale Bandung used 7,568 of 8,192 tokens for
reasoning, leaving 624 for final content. All prompts plus generated outputs fit the
configured context. Output truncation and representation errors are therefore separate
issues; increasing the allowance alone does not establish translation correctness.

A 131,072-token context and 32,768-token output allowance were discussed as a possible
later configuration, not applied or verified. Context/cache feasibility and a suitable
request deadline must be checked together before choosing it. The next integration
milestone remains an existing translation procedure calling Qwen through the normal
runner, with the same recording and validation boundaries used for other models.

### Implemented experiment configuration and launcher

The shared framework now loads an overall experiment JSON and references the existing
model connection/generation configs. Model serving is an independent operation with
its own script/configuration. Experiment execution neither starts/stops vLLM nor loads
weights. The serving session retains ownership of its component configs and adapter.

```text
scripts/run_experiment.py --config <experiment.json>
  -> execution/configuration.py       resolve and validate settings
  -> existing ModelRuntime adapter    selected once; credentials read on execution
  -> execution/runners/batch.py               input checks, case dispatch and aggregate records
      -> execution/scheduling.py      bounded concurrent endpoint cases
  -> execution/runners/case.py                direct/staged, optional repair/reconstruction
```

The loader lives under `execution/`, rather than adding a new package-root module.
Examples are `configs/experiments/gemini_direct.example.json` and
`deprecated/configs/slm-default-before-three-methods-20261112T134641Z/experiments/qwen35_4b/pilots/qwen_direct.example.json`.
Both select the existing structured development manifest;
that manifest is not an experimental train/test allocation. Copy/edit a config before
a deliberate run. The Qwen example references a manual connection example; replace it
with the exported connection for the actual running endpoint when appropriate.
Example generation settings are editable choices, not validated optimal settings.

| Field | Meaning and default |
| --- | --- |
| `format_version` | Required integer `1`. |
| `experiment_id` | Required fresh directory name using letters, digits, underscores or hyphens; starts with a letter/digit. |
| `purpose` | `development` (default) or `silver_generation`. This controls output organization, not input split membership or label acceptance. |
| `manifest` | Required existing JSON manifest or single-split CSV packet list. |
| `translation.system` | Required `direct`, `direct_compiled` or `staged`; all current methods require prepared `analyses`. |
| `translation.prompt_style` / `output_mode` | Defaults `few-shot` / `schema`. |
| `translation.correction` | Defaults false for configured experiments, including direct. Optional `reference_corrections` is 1 or 2 when enabled; the default enabled budget is 2. Contradictory settings are rejected. |
| `model.provider` | Required `gemini`, `chat_endpoint` or `openrouter`. |
| `model.name` | Required explicit model for Gemini/OpenRouter; local endpoint identity comes from connection_config and an optional name must match it. |
| `model.connection_config` | Required for chat_endpoint/OpenRouter, each using its own format; forbidden for Gemini. |
| `model.generation_config` | Optional thinking/sampling profile. Gemini maps thinking_level to thinkingConfig.thinkingLevel; OpenRouter maps reasoning_effort to reasoning.effort; endpoint controls remain capability-checked. Unsupported controls are rejected. |
| `model.stage_generation_configs` | Optional map from known stage names to generation-profile paths. Each profile overrides the global controls only for that stage; effective values and profile fingerprints are saved. |
| `model.temperature` | Defaults 1.0. Sampling profile files currently contain other controls, so temperature is specified here. |
| `model.max_output_tokens` | Defaults direct/direct_compiled 65,536 / staged 24,576 per call. A tokenizing chat_endpoint may instead use `"remaining_context"`: count the exact prompt and assign remaining context to output. Other providers require integers. |
| `model.request_timeout_seconds` | Defaults 90; existing adapter-specific limits apply. |
| `reconstruction` | Defaults false. True adds reconstruction using the same selected model. |
| `execution.concurrency` | Integer 1 to 64, default 1. Values above 1 currently require chat_endpoint; Gemini/OpenRouter remain at 1. This range is validation, not a hardware capacity recommendation. |
| `execution.stop_on_failure` | Defaults staged true / direct false; uncertain endpoint request termination still stops submission. |
| `output_root` | Defaults `runs`; the destination is `<output_root>/<purpose>/<experiment_id>/`. |

OpenRouter connection format v1 contains base_url, api_key_env and explicit provider
preferences (only, allow_fallbacks, require_parameters), plus optional idle timeout and
same-snapshot model aliases. It uses the HTTPS OpenRouter endpoint and requires
parameter-support filtering. Initial experiments select DeepInfra FP8 with fallback
off. The gateway loads OPENROUTER_API_KEY only when entering a model stage; no secrets
enter prepared requests or metadata. Context/output/schema support remains dependent
on the selected model/host and must be verified through saved responses.

The hosted adapter supports streamed requests with a configurable total deadline
(the prepared pilot uses 600 seconds) and idle timeout (180 seconds), without
automatic retry after uncertain submission. As with local streamed endpoints, an
uncertain request stops further batch submission even when stop_on_failure is false.
Reasoning is saved separately from final content; OpenRouter completion_tokens may
already include reasoning, so do not add the reasoning breakdown to total_tokens.
Reported cost remains in native_usage when supplied. See the official
[chat API](https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion),
[routing](https://openrouter.ai/docs/guides/routing/provider-selection) and
[schema support](https://openrouter.ai/docs/guides/features/structured-outputs).

All config references are project-root-relative, even when the JSON lives in
`configs/experiments/`; absolute paths are also supported. Unknown fields, duplicate
JSON keys and invalid types are rejected. The launcher accepts an explicit `--env-file`
and optional `--project-root`; it does not discover env files or persist credentials.
Settings come from the config plus documented defaults; there are no overlapping
generation CLI overrides in this initial launcher. Gemini's existing flag-based route
can still use environment model names, while configured experiments require a name.

From the project root, an explicitly authorized Gemini run would use:

```powershell
python scripts/run_experiment.py --config configs/experiments/gemini_direct.example.json --env-file .env.local
```

The same Python entry point works from a Linux `.sh` script and a Windows `.ps1` script.
Use the appropriate installed interpreter, such as `python3` on Linux. It needs no
GPU-serving environment when calling a remote endpoint or Gemini. API/model execution
begins when the launcher is invoked; documentation is not authorization to run it.

New configured experiments save `experiment.json` (effective settings, prompt versions,
model policy and config hashes), `packets.json` (ordered selection, packet hashes and
declared split), `packet_validation.json` and `summary.json`. Per-case artifacts use
`cases/<packet_id>/<run_id>/` with the existing numbered layout. The adapter instance
resolved from the connection is reused throughout the batch. Invalid input prevents
model calls; failures/interrupts retain the batch's existing records and unstarted IDs.
The launcher refuses an existing experiment directory. Reruns use a new experiment ID;
automatic resume and retry scheduling are not implemented. Old flag-based commands
keep their layout, and historical outputs are unchanged.
CSV selections without `case_label` use the supplied case ID in summaries; no display
label is required to record a completed translation. On Windows, a shorter `output_root`
can help keep deeply nested stage/transport artifact paths within host path limits.

This implements the single-model configuration/launcher foundation. Subsequent work
added saved-pair reconstruction evaluation and the direct/staged comparison launcher.
Remaining work includes per-stage model routing, general model grids, saved-run input
selection and silver selection/export. Selecting the
silver-generation purpose only records candidate-generation execution. It does not
create an accepted label pool or train a model. The proposed normalized direct-call
subdirectory layout remains deferred.

Verification was read-only source inspection. No automated tests, compilation, fixture
or prompt execution, model calls, serving commands or experimental runs accompanied
this increment. Runtime verification remains pending explicit authorization.

The subsequent authorized [two-case launcher check](../runs/development/g2/review.md)
ran Gemini direct translation on Wonosari and Bale Bandung through
`scripts/run_experiment.py --config configs/experiments/gemini_two_case_check.json`.
Both completed with first-pass structural acceptance: two calls/attempts, no repairs
or reconstruction, 22,014 reported tokens. The primary inspected resolved settings,
input membership, records and final SRs; source spot checks still found semantic issues.
Original setup failures made zero model calls and are retained. A short experiment
ID avoided the Windows temporary-file path limit. No implementation fix, automated
suite, staged/endpoint execution or additional paid retry accompanied this check.

The current launcher selects one config with `--config`. A shell script can execute
an explicit ordered list using that command. The additional `scripts/run_comparison.py`
selects direct, staged or both from one shared experiment template. It snapshots concrete
configs, resolves every selected condition before model calls, and stops on a failed or
interrupted condition. Directory-wide/arbitrary suites, subset selection and automatic
resume remain unimplemented. See [the run log](EXPERIMENT_RUN_LOG.md) for command examples
and current execution status; this launcher has source inspection only.

### Concurrent endpoint cases: handover, 28 October 2026

The configured launcher and batch CLI now accept bounded endpoint concurrency.
`configuration.py` validates/passes `execution.concurrency`; `batch.py` owns case
records and delegates parallel work to `scheduling.py`. Gemini is explicitly limited
to concurrency 1 while the shared chat adapter supports the concurrent path.
`case.py`, translation prompts and stage dependencies are unchanged. Serving remains
independent; experiments reuse the selected endpoint and never launch model weights.

At most the configured number of complete case workflows are in flight. Workers
write only their own case directories. The calling coordinator alone writes the
batch summary and emits progress. Summaries distinguish unstarted `not_run_packet_ids`
from `active_packet_ids`, preserve normal result rows in manifest order, aggregate
usage, and record elapsed wall time. Duplicate packet IDs are refused before dispatch.
Unexpected worker exceptions retain a safe type/category and available run pointer.

Stop-on-failure or an uncertain submitted request stops new dispatch; active cases
finish and their outcomes are recorded. For concurrent CLI runs, Ctrl-C changes the
batch to `draining` and waits for active case workflows, then records `interrupted`.
It does not cancel server generation or forcibly terminate threads. This can take
until request deadlines. SIGTERM/host loss and batch resume are separate concerns;
partial files and the last active/unstarted membership remain inspection evidence.

The prepared experiment `deprecated/configs/slm-default-before-three-methods-20261112T134641Z/experiments/qwen35_4b/pilots/qwen_two_case_concurrent.json` uses
Wonosari and Bale Bandung, direct few-shot translation, native schema output,
non-thinking generation, temperature 0.7, 16,384 output tokens, a 7,200-second deadline,
no correction/reconstruction, and concurrency 2. It selects the exported connection
`work/serving/connections/qwen-concurrent-001.json`. Output is
`runs/development/qwen_direct_two_case_concurrent/`; use a fresh experiment ID for
another run. Endpoint readiness/model preflight before case dispatch and batch ETA
are still pending; request/response model checks remain in the adapter.

Verification is static source/config inspection and Ruff only. No tests, fixture
execution, model calls, serving restart, deployment or concurrent performance run
was performed. First run this two-case experiment explicitly; compare a fresh
concurrency-1 condition with the same inputs/settings before claiming a speedup.

## Step 6: Training boundary and initial implementation

The 15 November implementation is documented in
[SFT_IMPLEMENTATION.md](SFT_IMPLEMENTATION.md). A separate `training/` package now
implements frozen pair preparation, tokenizer profiling, fixed-recipe Qwen3.5-9B
BF16 LoRA, lowest-validation-loss selection, full-state resume and adapter/merged
export. Configs are under `configs/training/`. This is source/static verification;
GPU training, export reload and local fine-tuned serving remain unverified. Loss
selection replaces the earlier proposed semantic shortlist for the first experiment.
The preceding planning discussion below is retained as design history.

The [SFT experiment draft](SFT_EXPERIMENT_DRAFT.md) records the 31 October discussion:
direct final-SR SFT using silver pairs, LoRA, a DGX-first feasibility pilot, and separate
loss/semantic evaluation schedules. It is a rough research structure, not an implemented
training interface or frozen experimental protocol. Finalize it after packet and
translation development; numerical settings and evaluation rules remain provisional.

Training lives in a sibling package outside `spo_legal`, tentatively named `training/`.
It owns training-data formatting, model training, validation during training, and
checkpoint export. It may reuse packet readers, SR validation, and prompt utilities
where appropriate. Inference through a served endpoint remains a separate operation
from the model forward/backward passes used to update weights.

```text
NL train/validation packets + corresponding silver SR
  → prepare training examples
  → fine-tune
  → checkpoint or base-model-plus-LoRA reference
  → model serving
  → normal spo_legal inference
  → comparison on the shared held-out NL test packets
```

Join NL and SR by packet ID and record the exact input versions. Combined examples
required by a training framework are derived training artifacts; the canonical NL
and silver SR pools remain separate.

Training records belong under `runs/training/<run_id>/` and identify dataset
membership, configuration, metrics, and checkpoint locations. The resulting model
uses the same inference workflow as the original model when compared.

The initial packet-to-final-SR implementation now exists in `training/`; stage-specific
training still needs separately assessed intermediate targets. The fixed first recipe
uses native Transformers/PEFT/TRL, BF16 language-only LoRA and validation-loss selection.
Pilot/full configs share the workflow. The first real preparation export contains
117 unreviewed silver training pairs and zero reviewed validation pairs. Training,
tokenizer profiling, checkpoint reload and export runtime verification remain later
explicit executions; no GPU job or model call accompanied implementation. Local
fine-tuned artifact launching in the owned serving supervisor remains separate work.

