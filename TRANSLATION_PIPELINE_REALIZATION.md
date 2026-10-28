# Translation realization: direct and staged systems

Status: working documentation updated on 27 October 2026. This file connects the
[conceptual design](TRANSLATION_PIPELINE_DESIGN.md) to concrete intermediate outputs
and the implementation boundary. It records decisions discussed in conversation; discussion
continues there, and this document is updated accordingly. It is not an executable
specification, a task queue, or an automatically loaded model prompt.

The current direct implementation is translator v0.10: one joint initial translation call
per prepared packet, followed by eligible structural reference correction. The prompt
now places shared referent resolution/minimal mention substitution before connected
decomposition and graph construction, favoring events as subjects of their properties.
It returns only v0.2 SR JSON, without a saved reference rewrite or decomposition tree.
V0.10 prioritizes a direct SPO whenever sufficient, keeps identifying entity descriptions
in labels while decomposing relationships, checks argument roles and constructs event
statements before their groups. Its two revised fictional pairs include simple direct
and conceptual relationships. Its [five-case run](runs/development/20261026-direct-v010-five-case/review.md)
accepted four SRs structurally and rejected Bale Bandung's correction-created cycle.
Source inspection found local role/item improvements alongside severe accepted repair
damage. No tests, reruns, fixes, reconstruction or independent judging were performed.
The preceding authorized [v0.9 five-case run](runs/development/20261026-direct-v09-five-case/review.md)
exercised v0.9 and its preceding demonstrations: four structurally accepted
SRs and a rejected initial cycle in Bale Bandung, with one first-pass valid case.
Source inspection found substantial errors, including hidden definitions and incorrect
roles. No tests, reconstruction or independent semantic judging were run.

The earlier v0.8 implementation was extracted as the selectable `direct` system with
model execution supplied through a runtime interface. Its templates were initially
moved without rewriting their bytes. That refactor received source inspection first.
The later authorized [five-case direct check](runs/development/20261025-direct-refactor-five-case/verification.md)
exercised the translation-only path: four accepted SRs and one cycle rejection after
correction, with no import, configuration or transport failures. Its five initial
request bodies matched the previous v0.8 run byte for byte. No reconstruction,
independent semantic judging or broad test suite was run.
The first staged implementation now provides the saved substitution, decomposition and
graph stages described below. Its first authorized [three-case run](runs/development/20261027-staged-v01-hard-three/review.md)
stopped every case at reference validation: overlapping substitutions or nonexistent
quote occurrences. No resolved handoff, decomposition, graph or final SR was produced.
Three normal requests used 31,204 tokens; no fixes, reruns, tests or reconstruction.
Hosted adapters and model profiles remain proposed.

## Current staged implementation

After the first v0.1 run, v0.2 changed the reference annotation mechanism. Decomposition and graph
receive no original text. References returns a complete reference-annotated copy instead
of an occurrence-based edit list. The later [annotation attempt](runs/development/20261027-annot2/review.md)
received three normal responses, all rejected at references for nested tags or source
copy changes. Local path failures and their recovery are preserved; no paid response
was repeated. No code/prompt fixes, automated tests, corrections or downstream calls
were performed. Historical v0.1 requests/outputs remain unchanged.

The v0.3 prompt-only revision distinguishes a whole phrase
from the reference embedded inside it, preserves relational head words, requires flat
tags, and reinforces exact copying of noisy judicial text. Both fictional demonstration
chains and their downstream handoffs were updated together. Parser behavior and response
contracts were unchanged. The later [v0.3 run](runs/development/20261027-a3/review.md)
completed Bale Bandung structurally, rejected Bondowoso's source changes and reached
MAX_TOKENS during Sleman's decomposition. Its source review found remaining semantic
errors. See [PROMPTING.md](PROMPTING.md) for the revision and its literature rationale.

Current prompts are v0.4. The staged projection consumes prepared `analyses`, retains
article/charge and element membership through all three calls, and checks decomposition
against fixed container IDs, headings and passage membership. Article-level passages
outside element discussions retain their own ordered shared sections. Labels are
container metadata, not additional source assertions. One shared dictionary spans the
case; joint provisions and combined elements follow the prepared index. Missing scope
is rejected before the first model call rather than inferred automatically. The six
[structured development copies](data/development/staged/README.md) supply manually
prepared membership without rewriting archived packets or selected text.

The staged default output ceiling is now 24,576 tokens per call. Single/batch
`--max-output-tokens` sets another positive integer; provider-specific model limits
still apply. Direct/standalone verbalization defaults remain 8,192. The request's neutral
setting reaches Gemini serialization and is saved with run/batch metadata. Correction
remains disabled by default, with no intermediate repair. V0.4 has source inspection
only: no tests, prompt-compilation checks or model calls have exercised it.

Select `--translation-system staged` in `translate`, `run`, or `scripts/run_batch.py`.
This first version makes three initial calls per complete prepared packet, keeping
element discussions organized within the decomposition. All three use the configured
translator model through the existing runtime; no provider/model is hardcoded in stages.
The original packet and upstream packet preparation stay unchanged. Model input presents
only IDs/text in clearly labelled CONTEXT and SELECTED PASSAGES blocks, retaining passage
order and exact text/newlines, inside prepared article/element containers derived from
the packet's `analyses` index. The upstream packet builder itself is unchanged.

| Stage | Model output | Code-produced inspection output |
| --- | --- | --- |
| References | `objects`, full annotated `passages`, optional `context`/`issues` | `resolved.json` with complete resolved passages/context; `replacements.json` with code-derived source/resolved positions |
| Decomposition | `sections` of source-anchored units, `shared_occurrences`, optional `issues` | `source_links.json`, plus a nested `tree.json` derived from parent links |
| Graph | `new_objects`, `sections` of graph records, `unit_statements`, `occurrence_objects`, optional `issues` | `mappings.json`, followed by assembled v0.2 SR and final structural validation |

Stage schemas are defined in `spo_legal/translation/staged/contracts.py`; prompts and two
connected fictional demonstrations live in that folder's `prompt_templates/`. Demonstration
inputs for later stages are derived from the preceding reference/decomposition records.
Corrected development-case answers are not supplied as examples.

Reference response contract v2 contains objects and every selected passage as {id, text},
in the original order. Text is copied exactly with <ref id="o_id">mention</ref> annotations.
Code strips only those tags and requires exact source equality, including whitespace,
punctuation, case and newlines. Unknown IDs, malformed/nested tags and ordinary mentions
cutting through words are rejected. There is no word-number/offset/occurrence generation
task for the LLM. The copied text is not HTML-escaped or parsed as arbitrary XML.

An attached suffix is marked as nenek<ref id="o_terdakwa" form="suffix">nya</ref>.
Code replaces just nya (or -nya) with a space and the ID, preserving the lexical head
and surrounding punctuation. Standalone nya is a normal whole-mention annotation.
All references are rendered against the unchanged source in one pass, avoiding position
drift after earlier replacements. Optional context annotations use the same exact-copy
rule; omitted context is carried forward unchanged. Code derives both source and resolved
coordinates for inspection. Exact copying cannot establish antecedent/span correctness;
quantifiers or relationships wrongly swallowed by a tag remain semantic errors. No
omitted actors or other participants are inserted into the resolved passage.

Decomposition uses flat units with `id`, exact `text`, `passage_id`, `parent_id`, and
`connector`. Optional `source` can only be resolved; optional
`occurrence` distinguishes repeated fragments. Optional `about` identifies the object/unit
being qualified; `arguments` records supported omitted participants separately from text.
Shared occurrences connect separate units discussing the same supported action. Parent
links must be acyclic and remain in one section. Every selected passage must have a unit;
this does not prove that every meaning was retained. Context cannot be quoted as a unit.
Code also saves a nested view; it is not a second independently generated decomposition.

Decomposition receives only the complete resolved passages/context and established
objects, without a second copy of original text. Graph construction receives only the
saved decomposition and established objects. The prompt requires reporting missing/conflicting intermediate
information rather than silently bypassing it. Code preserves established objects and
copies section order/headings from decomposition. A missing source heading is stored as
empty in decomposition and gets the neutral container label `Uraian pertimbangan` in the
final core, because existing v0.2 requires a nonempty heading. This label is not a source
quotation. Each unit needs a mapping entry; empty mappings remain visible, including
structural headings. Mappings refer to the initial assembled graph, not later repairs.

### Failure and correction controls

For staged execution, `enable_correction` defaults to false. CLI `--correction` enables
the existing **final-SR reference repair only**; `--no-correction` disables it.
`--reference-corrections 0|1|2` provides an explicit budget; otherwise staged defaults to
zero and direct to two. Explicit enabling with a zero budget is rejected. Intermediate
repair is not implemented. Invalid intermediate output stops that case and saves its
stage report; no silent retry, direct fallback or independent judge is added. Provider
transport retries remain a separate, recorded existing policy.

Batch `--stop-on-failure` defaults to true for staged and false for direct.
`--no-stop-on-failure` records a failed case and proceeds to the next case. Dependent
stages of the failed case remain unrun. Summary records retain unstarted packet IDs.
Failure categories, per-stage statuses, prompt versions, requests/responses and usage
are retained. Contract validation, model-reported issues and semantic review are distinct.

Staged v0.1 uses the live/injected model-runtime boundary. The existing fixture mode
accepts only a final SR, so it is rejected for staged execution before run creation;
it does not simulate the three stages. Saved-stage replay/resume and per-stage model
selection are not implemented. A live run or any tests require separate user authorization.

## Objective and starting boundary

Translate explicit judicial reasoning into faithful, connected SPO statements. Preserve
what the court states, including definitions, qualifications, evidence, conclusions,
and stated grounds. Do not supply missing premises or independently decide guilt.

Start with an already prepared packet and its selected element discussions. Input
selection is upstream, not another translation stage. Read a complete unsur discussion
before decomposing its parts, with supplied context available for reference resolution.
Preserve actual combined-element discussions and references across sections.

The direct projection keeps passage/context IDs and text. Staged v0.4 additionally
consumes the prepared `analyses` index and carries its fixed article/element containers
through each call. This uses existing packet metadata; it does not change the upstream
extraction experiment or rewrite selected passages.

## Concrete procedure and its outputs

```text
Prepared element discussion + relevant supplied context
                         |
                         v
Shared referents + passage with referent substitutions
                         |
                         v
Decomposition tree retaining wording, attachments and scope
                         |
                         v
Connected graph: shared objects/events + SPO edges and groups
                         |
                         v
The same graph packaged as v0.2 representation JSON
```

These are semantic responsibilities and proposed observable artifacts. They do not
require one model call each. Direct v0.9 instructs these responsibilities within one
call and exposes only the candidate SR; it does not save the intermediate rows below.
JSON packaging is formatting, not a separate interpretation.

| Responsibility | Input | Output |
| --- | --- | --- |
| Identify and reuse referents | Original passages, context, and available case referents | Shared object descriptions, substituted passages, and mention-to-source links |
| Decompose connected meanings | Resolved passages and object descriptions | A tree of clauses and attached relationships, with resolved-source links and cross-references |
| Construct the graph | Saved decomposition and referent descriptions | Event/object declarations, SPO statements, explicit AND/OR groups where needed, and tree-to-SPO mappings |
| Package the graph | Those declarations and records, plus source section membership | Candidate v0.2 `objects` and ordered `sections` |

The original text remains preserved beside derivatives. Referent substitution, decomposition,
and graph construction can reveal missing referents; extend the shared dictionary
without silently replacing established identities. Reuse relations for the same
meaning and direction, while preserving differences in qualification or scope.

## Worked reference substitution: Bondowoso p220

The source is [the substantive Bondowoso packet](deprecated/data/packets/bondowoso_substantive.json),
passage `p220`. The complete unsur provides context; this example covers one passage.
It is an illustrative researcher draft, not gold or a new model result.

Original wording:

> bahwa terdakwa mengambil buah kelapa karena disuruh neneknya yaitu saksi karyati alias b niwati dengan maksud untuk dijual dan uang hasil penjualannya dipergunakan untuk membeli obat neneknya namun belum sempat dijual terdakwa telah ditangkap oleh pihak yang berwajib berdasarkan laporan saksi moh samsud berikut dengan barang bukti buah kelapa

The first transformation substitutes referents. It does not paraphrase the verbs,
change voice, simplify the account, or replace its connectors with new wording.
Descriptions of identified referents accompany the substituted text:

```json
{
  "terdakwa": "terdakwa dalam perkara ini",
  "buah_kelapa": "buah kelapa yang dibahas dalam pengambilan ini",
  "nenek": "nenek terdakwa, saksi karyati alias b niwati",
  "uang_hasil_penjualan": "uang hasil penjualan buah kelapa yang dimaksud",
  "obat_nenek": "obat nenek terdakwa",
  "pihak_berwajib": "pihak yang berwajib",
  "laporan_moh_samsud": "laporan saksi moh samsud",
  "moh_samsud": "saksi moh samsud"
}
```

Substituted wording, with line breaks added only for display:

```text
bahwa terdakwa mengambil buah_kelapa
karena disuruh nenek
dengan maksud untuk dijual
dan uang_hasil_penjualan dipergunakan untuk membeli obat_nenek
namun belum sempat dijual terdakwa telah ditangkap oleh pihak_berwajib
berdasarkan laporan_moh_samsud
berikut dengan barang bukti buah_kelapa
```

Replacing a descriptive noun phrase must not discard the description. The next
stage receives both the substituted wording and the object descriptions. Expressed
relationships inside descriptions, such as the grandmother relationship or the
report's author, may also need explicit graph edges.

Object descriptions identify referents; they must not become a place to hide entire
actions or claims. Do not resolve ambiguous mentions or merge different events merely
because their words or participants match.

## Worked decomposition tree

A passage or sentence is a starting container, not an atomic meaning. Identify its
main clauses, then inspect each attached phrase or clause recursively. Retain what
each part qualifies. Do not split mechanically at every comma or conjunction.

For this example, the readable intermediate output is:

```text
p220
|
|-- terdakwa mengambil buah_kelapa
|   |-- karena
|   |   `-- [terdakwa] disuruh nenek
|   `-- dengan maksud
|       |-- [buah_kelapa] dijual
|       `-- dan: uang_hasil_penjualan dipergunakan
|           `-- untuk
|               `-- membeli obat_nenek
|
`-- namun
    |-- [buah_kelapa] belum sempat dijual
    `-- terdakwa telah ditangkap
        |-- oleh
        |   `-- pihak_berwajib
        |-- berdasarkan
        |   `-- laporan_moh_samsud
        `-- berikut dengan barang bukti
            `-- buah_kelapa
```

Square brackets mark a recovered omitted referent, not new source wording. The sale
and medicine purchase remain inside the intended plan. The later sale mention refers
to the same proposed sale. The arrest is connected to its not having been possible
yet; this is not a claim that a sale could never happen.

Stop splitting when a relationship can be expressed clearly and its attachments have
a clear destination. A meaningful clause can require several SPOs. Do not turn every
leaf into an independently asserted fact or every connector into its own proposition.

A tree follows the source's attachments, while cross-references record shared people,
items, events and claims across its branches. Staged v0.1 implements the parent-linked
contract above. The readable tree here remains an illustrative researcher draft;
ambiguous interpretation must be reported rather than resolved by a new premise.

## From tree branches to graph edges

Graph construction chooses direct relations, event referents, or claim references.
It does not turn every tree node into an event. An item's property can remain direct;
an event can connect participants and circumstances; a claim reference can receive
attribution, stated grounds or an assessment.

For the passage above, introduce event referents alongside the ordinary objects:

```text
e_ambil   = pengambilan buah kelapa dalam passage ini
e_jual    = penjualan buah kelapa yang dimaksud
e_beli    = pembelian obat yang menjadi tujuan penggunaan hasil
e_tangkap = penangkapan terdakwa dalam passage ini
```

The worked proposal uses events as subjects of their properties:

```text
e_ambil -- dilakukan_oleh ------> terdakwa
e_ambil -- barang_yang_diambil -> buah_kelapa
e_ambil -- karena_disuruh_oleh -> nenek
e_ambil -- dengan_maksud ------> e_jual

e_jual -- barang_yang_dijual --> buah_kelapa
e_jual -- hasil_yang_dimaksud -> uang_hasil_penjualan
uang_hasil_penjualan -- dimaksudkan_untuk -> e_beli
e_beli -- barang_yang_dibeli -> obat_nenek

e_tangkap -- dilakukan_oleh --------------> pihak_berwajib
e_tangkap -- terhadap --------------------> terdakwa
e_tangkap -- berdasarkan -----------------> laporan_moh_samsud
e_tangkap -- berikut_dengan_barang_bukti -> buah_kelapa
e_jual -- belum_sempat_dilakukan_ketika -> e_tangkap

nenek -- nenek_dari -> terdakwa
laporan_moh_samsud -- disampaikan_oleh -> moh_samsud
obat_nenek -- untuk -> nenek
```

Each line is an SPO edge; common IDs connect the graph. Predicate wording is a
proposal, not a fixed vocabulary. Creating an event ID does not itself assert that
the event happened. Preserve its intended, denied, conditional or attributed scope.
This event-first direction is now preferred by direct v0.9 and its fictional examples.
The edges above remain an illustrative researcher proposal, not a runtime answer
supplied for Bondowoso. Historical outputs are not rewritten.

A source link points to original packet wording, preferably a passage ID and an
exact character span. Keep original and rewritten coordinates distinct. A tree-to-SPO
link records which branches produced which statement IDs. These mappings remain
outside the final semantic core; they support inspection and do not prove fidelity.

The final core remains shared `objects` plus ordered `sections`, each containing
`id`, `heading`, `statements` and `groups`. JSON assembly adds no new meaning.

## Two selectable translation systems

The system choice concerns how initial translation is performed. Keep it
separate from model selection and from the outer validation/correction/reconstruction
workflow. Both systems sit inside the translation part of `translate` or `run`;
they do not replace the distinction between those commands and `verbalize`.

| System | Initial translation flow | Saved semantic outputs |
| --- | --- | --- |
| `direct` | Original packet -> referent resolution/substitution, decomposition and graph construction inside one main call -> candidate SR | Candidate SR only; no separately inspected rewrite or decomposition |
| `direct` with a separate rewrite stage (proposed) | Saved reference substitution -> one main translation call -> candidate SR | Object list, substituted input and source mapping, then candidate SR |
| `staged` | Reference substitution -> explicit decomposition -> graph construction -> deterministic packaging | Object list/substitutions, decomposition tree, graph/SPO records, mappings and candidate SR |

Both `direct` and `staged` are implemented. Direct remains the default; its referent
handling is internal. Staged exposes three saved semantic stages. A separate two-call
direct-with-rewrite variant remains proposed. There is no staged-to-direct fallback.

For current `direct`, this is one main logical model call. A future separately executed
reference-substitution stage would make two initial calls. Corrections, HTTP retries,
reconstruction and judging are additional work and must be counted separately. Staged
v0.1 makes three initial calls for the complete packet; sections stay inside those calls.
These counts describe one translation invocation. A case processed through several
element invocations can require more calls; record the actual number of input units.

Both systems consume the same selected-source boundary and return the same v0.2 SR
contract. A shared dictionary is scoped to the case, not recreated independently for
each element. Intermediate mappings and stage metadata are additional artifacts.

In the staged system, downstream work must actually consume the saved intermediate
output. Generating a tree for display while independently translating the source again
would not establish that the graph was constructed from that tree. The initial v0.1
design supplied original wording for support inspection. Since v0.2, downstream prompts
exclude it; original text remains available outside model inputs for external review.

## Code boundary and planned extensions

The layout separates translation systems from model execution. Planned files are
marked explicitly:

```text
spo_legal/
|-- translation/
|   |-- contracts.py          # shared translation input/result boundary
|   |-- registry.py           # select direct or staged explicitly
|   |-- direct/
|   |   |-- system.py
|   |   |-- prompts.py
|   |   `-- prompt_templates/
|   |-- staged/               # implemented v0.1; first run rejected reference outputs
|   |   |-- system.py
|   |   |-- contracts.py
|   |   |-- references.py
|   |   |-- decomposition.py
|   |   |-- graph.py
|   |   |-- prompts.py
|   |   `-- prompt_templates/
|   `-- references.py         # planned shared optional substitution stage
|
|-- models/
|   |-- contracts.py          # neutral request, response and model-runtime interface
|   |-- runtime.py            # construct installed adapters; profiles are future work
|   |-- transport.py          # shared urllib/DNS/TLS classification
|   `-- adapters/
|       |-- gemini/
|       |   |-- settings.py   # Gemini credentials and model-name handling
|       |   |-- client.py     # Gemini REST, retry/parsing and counter conversion
|       |   `-- runtime.py    # neutral request/stage binding
|       `-- chat_endpoint.py  # future adapter for a compatible hosted endpoint
|
|-- prompts/common.py        # reusable prompt structures, resources and formatting
|-- correction/              # procedure, edit policy, compiler and template
|-- reconstruction/          # procedure, source-free compiler and fixture rendering
|-- execution/
|   |-- case.py              # coordinate one packet or supplied SR
|   |-- batch.py             # reusable execute_batch() and CLI wrapper
|   |-- calls.py             # recorded model requests and completions
|   |-- recording.py         # artifact writing, metadata and structural reports
|   |-- layout.py            # deterministic artifact paths
|   `-- usage.py             # aggregate standardized token counters
|-- representation/
|   |-- __init__.py
|   `-- schema.py            # shared SR parsing and structural validation
|-- errors.py                # shared safe input/configuration categories
`-- diagnostics.py           # provider-neutral failure guidance
```

The direct, registry/contracts and model-runtime modules are implemented. The direct
procedure uses its own `translation/direct/prompts.py` compiler and templates. Shared
prompt utilities live in `prompts/common.py`; correction and reconstruction each own
their compiler/template. The root Gemini/network/prompt/correction implementations
have been relocated, with active imports and package resources updated. Shared SR
rules and genuinely shared preparation should not drift into duplicated versions.
The batch script is a thin entry point into `execution/batch.py`. Its reusable
`execute_batch()` function owns selection checks, iteration, progress and aggregate
records; `main()` only handles CLI options/output. `execution/case.py` coordinates the
selected translation and calls `correction/procedure.py` or
`reconstruction/procedure.py` when requested. Internal method stages are declared in
the translation contract rather than imported from staged code by the shared runner.
The 28 October extraction retains layout v3, existing prompts and generation controls;
new experiment configuration and revised output routing remain later work. No tests,
compilation, fixture runs or model calls were performed for this extraction.
The follow-up cleanup removes the root compatibility runner/helper files and moves
SR parsing/validation into `representation/schema.py`. Active imports, package
discovery and bundle inventories use that location. Sectionizer runtime 1.3 supports
both the original schema path in retained archives and the new dependency path in
builder 0.9.3 archives; historical archives and outputs are not rewritten. Review of
this cleanup is also source-only, without tests, compilation or model calls.

The implemented translation boundary is:

```text
TranslationSystem.translate(packet, prompt_style, services)
    -> TranslationResult(raw_representation, selected_input, schema_version)
```

`TranslationServices` supplies recorded input, output-artifact and generation callbacks. The
generation callback uses the injected `ModelRuntime` or the supplied fixture response.
`DirectTranslationSystem` invokes it once; `StagedTranslationSystem` invokes it three
times when all preceding stages pass their checks. Stage requests, responses and metadata are
saved by the outer controller; final validation and correction remain outside the system.

System code specifies the semantic stage, instructions and expected response contract.
It does not instantiate a particular provider client, choose model names, read API
keys, or own reconstruction and evaluation. The outer runner handles shared final
validation and the configured bounded correction policy. Detailed semantic correction
and acceptance policies remain a separate discussion.

Existing top-level artifact categories remain. Staged intermediate outputs live under
`02_translation/01_references`, `02_decomposition`, and `03_graph`. The artifact layout
version is now 3; existing paths are preserved. Any further runtime layout
change must update deterministic path mapping and recorded metadata; do not rearrange
historical evidence to resemble a newer system.

## Model selection as an independent choice

Current model names remain configurable through CLI/environment settings. The shared
controller now passes a neutral `ModelRequest` to `ModelRuntime.prepare()`, saves its
prepared body, and calls `configure()` / `complete()` when generation is entered.
`models/adapters/gemini/` owns its settings, REST transport and runtime binding.
The CLI still offers Gemini/fixture; the batch runner accepts an explicit `--provider`
from installed model providers, defaulting to Gemini. Changing a key or model name
alone still cannot select an unsupported endpoint protocol.

Python callers can supply their own runtime using
`execute(provider=<matching-name>, model_runtime=<runtime>)`. The runtime must implement
the contract in `models/contracts.py`, including credential-free request/response metadata.
Fixture runs do not accept a model runtime. An external runtime can own model selection
without modifying the direct translation system.

The proposed next configuration layer supplies model profiles outside each system.
A profile supplies the adapter, model identifier, endpoint where applicable, credential
environment-variable name, and generation settings. Stage-to-profile assignments can
initially point every stage to one profile; they need not require different models.

Illustrative future configuration, not accepted by the current CLI:

```json
{
  "translation": {
    "system": "direct",
    "reference_rewriting": false
  },
  "stage_models": {
    "references": "main",
    "translation": "main",
    "decomposition": "main",
    "graph": "main"
  },
  "model_profiles": {
    "main": {
      "adapter": "gemini",
      "model": "<configured-model-id>",
      "api_key_env": "GEMINI_API_KEY"
    }
  }
}
```

A future hosted small-model profile could instead specify:

```json
{
  "adapter": "chat_endpoint",
  "base_url": "http://127.0.0.1:8000/v1",
  "model": "<served-checkpoint-id>",
  "api_key_env": "HOSTED_MODEL_API_KEY"
}
```

The adapter must match the server's actual protocol. Local model-process launch,
weight loading and fine-tuning are outside the translation system. The runtime
interface can later be supplied by an external package or service without rewriting
the translation stages. Authentication is supplied only when the endpoint requires it.

Adapters translate a neutral prompt/response contract into provider-specific requests
and return text, finish status, returned model identity, usage and attempt information.
The Gemini client keeps native numeric `usage` and adds standardized `normalized_usage`;
shared aggregation reads only the latter. Existing runs keep their original saved
summaries. Reaggregating older raw metadata without normalized fields leaves those
counters unknown rather than importing provider aliases into shared usage code.
Support for structured output, context limits and generation parameters is adapter/model
specific: do not assume that every hosted model supports Gemini's request features.
Unsupported modes must be explicit, rather than silently switching models or formats.
Preserve exact credential-free requests and original responses. Unknown usage stays
unknown, not zero; secrets never enter artifacts.

## Experiment boundary and next implementation discussion

Changing `direct` to `staged` should not require changing the selected data, SR core,
verbalizer or evaluation interface. Changing the model profile should not require
editing the decomposition logic or system prompts. Record both choices independently,
including optional rewriting, stage prompts, generation settings, raw outputs, all
attempts, actual token usage and unresolved failures.

For a comparison of systems, hold the model and shared policies fixed where intended.
For a comparison of models, hold the translation system fixed where intended. Record
capability-driven differences rather than describing them as identical conditions.
Final semantic evaluation still uses the original judicial source; a good-looking tree,
valid JSON, or fluent reconstruction is not proof of preserved meaning.

Implementation status and remaining sequence:

1. Implemented: extract the direct path and inject model execution. The v0.8 refactor
   was exercised by the linked five-case run. Direct v0.9 subsequently updates the
   one-call prompt/examples with early referent handling and the tree-to-graph procedure;
   the linked five-case run records execution and remaining meaning errors. Shared
   correction policy remains v0.7.
2. Implemented: staged v0.1's reference substitution, decomposition and graph path,
   three stage contracts, connected examples and controls. The first three-case run
   rejected all reference outputs; downstream stages remain unexercised.
3. Next discussion: simplify the reference anchoring/selection contract, address the
   recorded meaning risks, then authorize any further implementation or runtime iteration.
4. Add a hosted-model adapter when its serving protocol and required capabilities are
   selected; model profiles remain external to both systems.

Intermediate contracts, graph-stage source access, initial call granularity and controls
are implemented as described above. Model-profile configuration and intermediate repair
remain future work. This document does not authorize model calls, tests, dataset generation
or new correction behavior.
