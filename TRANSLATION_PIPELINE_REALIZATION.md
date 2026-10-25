# Translation realization: direct and staged systems

Status: working documentation updated on 25 October 2026. This file connects the
[conceptual design](TRANSLATION_PIPELINE_DESIGN.md) to concrete intermediate outputs
and the implementation boundary. It records decisions discussed in conversation; discussion
continues there, and this document is updated accordingly. It is not an executable
specification, a task queue, or an automatically loaded model prompt.

The existing implementation is translator v0.8: one joint initial translation call
per prepared packet, followed by eligible structural reference correction. It returns
v0.2 SR JSON without a saved reference rewrite or decomposition tree. That approach
is now extracted as the selectable `direct` system, with model execution supplied
through a runtime interface. Its templates were moved without rewriting their bytes.
This refactor received source inspection only, without tests or model calls.
The later authorized [five-case direct check](runs/development/20261025-direct-refactor-five-case/verification.md)
exercised the translation-only path: four accepted SRs and one cycle rejection after
correction, with no import, configuration or transport failures. Its five initial
request bodies matched the previous v0.8 run byte for byte. No reconstruction,
independent semantic judging or broad test suite was run.
Optional reference substitution, intermediate tree contracts, the `staged` system,
hosted-model adapters and model-profile files remain proposed.

## Objective and starting boundary

Translate explicit judicial reasoning into faithful, connected SPO statements. Preserve
what the court states, including definitions, qualifications, evidence, conclusions,
and stated grounds. Do not supply missing premises or independently decide guilt.

Start with an already prepared packet and its selected element discussions. Input
selection is upstream, not another translation stage. Read a complete unsur discussion
before decomposing its parts, with supplied context available for reference resolution.
Preserve actual combined-element discussions and references across sections.

The current translator projection keeps passage/context IDs and text. Newer upstream
packets also provide an `analyses` index; current translation does not explicitly use
that index. Deciding how to consume it belongs to the input boundary of the refactor,
not to changing the upstream extraction experiment.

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

These are semantic responsibilities and observable artifacts. They do not require
one model call each. JSON packaging is formatting, not a separate interpretation.

| Responsibility | Input | Output |
| --- | --- | --- |
| Identify and reuse referents | Original passages, context, and available case referents | Shared object descriptions, substituted passages, and mention-to-source links |
| Decompose connected meanings | Original/substituted passages and object descriptions | A tree of clauses and attached relationships, with original source links and cross-references |
| Construct the graph | Saved decomposition and referent descriptions | Event/object declarations, SPO statements, explicit AND/OR groups where needed, and tree-to-SPO mappings |
| Package the graph | Those declarations and records, plus source section membership | Candidate v0.2 `objects` and ordered `sections` |

The original text remains preserved beside derivatives. Rewriting, decomposition,
and graph construction can reveal missing referents; extend the shared dictionary
without silently replacing established identities. Reuse relations for the same
meaning and direction, while preserving differences in qualification or scope.

## Worked reference substitution: Bondowoso p220

The source is [the substantive Bondowoso packet](data/packets/bondowoso_substantive.json),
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
items, events and claims across its branches. Its machine-readable node fields and
the representation of ambiguous attachment remain open design decisions; the tree
above illustrates the required content, not a frozen parser schema.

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
This event-first direction is documented for the proposed realization; the active
v0.8 instructions and historical outputs are not changed here.

A source link points to original packet wording, preferably a passage ID and an
exact character span. Keep original and rewritten coordinates distinct. A tree-to-SPO
link records which branches produced which statement IDs. These mappings remain
outside the final semantic core; they support inspection and do not prove fidelity.

The final core remains shared `objects` plus ordered `sections`, each containing
`id`, `heading`, `statements` and `groups`. JSON assembly adds no new meaning.

## Two selectable translation systems

The proposed system choice concerns how initial translation is performed. Keep it
separate from model selection and from the outer validation/correction/reconstruction
workflow. Both systems sit inside the translation part of `translate` or `run`;
they do not replace the distinction between those commands and `verbalize`.

| System | Initial translation flow | Saved semantic outputs |
| --- | --- | --- |
| `direct` | Original packet -> one main translation call -> candidate SR | Candidate SR; no claim that a separately inspected decomposition exists |
| `direct` with reference rewriting | Reference substitution -> one main translation call -> candidate SR | Object list, substituted input and source mapping, then candidate SR |
| `staged` | Reference substitution -> explicit decomposition -> graph construction -> deterministic packaging | Object list/substitutions, decomposition tree, graph/SPO records, mappings and candidate SR |

Only `direct` without reference rewriting is currently implemented. Select it with
`--translation-system direct`, or omit the option to retain the same default. The CLI
and batch runner reject other system names; there is no staged-to-direct fallback.

For `direct`, this is one main logical model call, or two initial calls when a separate
model performs reference substitution. Corrections, HTTP retries, reconstruction and
judging are additional work and must be counted separately. A staged realization with
one call for each of its three semantic stages would have three initial calls; exact
call boundaries and packet-versus-element batching are not fixed by this document.
These counts describe one translation invocation. A case processed through several
element invocations can require more calls; record the actual number of input units.

Both systems consume the same selected-source boundary and return the same v0.2 SR
contract. A shared dictionary is scoped to the case, not recreated independently for
each element. Intermediate mappings and stage metadata are additional artifacts.

In the staged system, downstream work must actually consume the saved intermediate
output. Generating a tree for display while independently translating the source again
would not establish that the graph was constructed from that tree. Whether graph
construction can also read original wording is an explicit experimental choice.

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
|   |-- staged/               # planned; not created yet
|   |   |-- system.py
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
|-- correction/             # edit policy, compiler and template
|-- reconstruction/         # source-free compiler, template and fixture rendering
|-- batch.py                 # shared manifest-based runner
|-- pipeline.py              # outer orchestration and stage recording
|-- schema.py                # shared final-SR validation
|-- errors.py                # shared safe input/configuration categories
|-- diagnostics.py           # provider-neutral failure guidance
|-- usage.py                 # aggregate standardized token counters
`-- artifacts.py             # deterministic artifact paths
```

The direct, registry/contracts and model-runtime modules are implemented. The direct
procedure uses its own `translation/direct/prompts.py` compiler and templates. Shared
prompt utilities live in `prompts/common.py`; correction and reconstruction each own
their compiler/template. The root Gemini/network/prompt/correction implementations
have been relocated, with active imports and package resources updated. Shared SR
rules and genuinely shared preparation should not drift into duplicated versions.
The batch script is only a thin entry point into `batch.py`.

The implemented translation boundary is:

```text
TranslationSystem.translate(packet, prompt_style, services)
    -> TranslationResult(raw_representation, selected_input, schema_version)
```

`TranslationServices` supplies recorded input storage and generation callbacks. The
generation callback uses the injected `ModelRuntime` or the supplied fixture response.
`DirectTranslationSystem` invokes it once. Stage requests, responses and metadata are
saved by the outer controller; final validation and correction remain outside the system.

System code specifies the semantic stage, instructions and expected response contract.
It does not instantiate a particular provider client, choose model names, read API
keys, or own reconstruction and evaluation. The outer runner handles shared final
validation and the configured bounded correction policy. Detailed semantic correction
and acceptance policies remain a separate discussion.

Existing top-level artifact categories remain the starting point. Proposed intermediate
outputs can live under `02_translation/` with named subdirectories. Any runtime layout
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

1. Implemented: extract the existing direct path and inject model execution, preserving
   its prompt and shared correction policy. Source inspection only; execution verification
   remains deferred until explicitly requested.
2. Add optional reference substitution with saved object descriptions, substituted
   wording and source mappings.
3. Implement the staged tree-to-graph path against concrete agreed intermediate records.
4. Add a hosted-model adapter when its serving protocol and required capabilities are
   selected; model profiles remain external to both systems.

Exact intermediate JSON schemas, graph-stage source access, call granularity, model-profile
configuration syntax and further CLI options still need agreement before their
implementation. This document does not authorize model calls, tests, dataset generation
or new correction behavior.
