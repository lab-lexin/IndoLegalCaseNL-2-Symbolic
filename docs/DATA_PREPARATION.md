# Data preparation: XML to NL packets

The output is a source-linked packet collection that translation can consume. The
audit and Luna sectionizer are the active preparation route. The older regex finder
and development material are archived under root-level `deprecated/`.

```text
Supplied XML
  -> inventory source conditions
  -> plan collection batches
  -> Luna selects reasoning; Python builds candidate packets
  -> apply export policy
  -> NL packet collection
  -> seeded selection and stratified case-level splits
  -> configurable nested training lists
```

## Follow the files

| File | Responsibility |
| --- | --- |
| `data_preparation/audit.py` | Inventory parseability, metadata, section conditions, damage markers and duplicates. |
| `data_preparation/xml_source.py` | Read XML while preserving original text offsets and tags; shared by new Luna builders. |
| `data_preparation/paths.py` | Resolve known historical paths to relocated artifacts while retaining their contents. |
| `data_preparation/collection.py` | Make seeded source CSVs from the audit; theft, other known categories, then unclassified. |
| `data_preparation/export.py` | Select and copy packets under a recorded review/scope policy; never change sectionizer outputs. |
| `data_preparation/catalog.py` | Join packet sources to audit categories and pin corpus reference counts. |
| `data_preparation/sampling.py` | Deterministic quota rounding, seeded draws and stratified ordering. |
| `data_preparation/splits.py` | Select a dataset composition, stratify whole cases and write split/subset CSVs. |
| `configs/data_preparation/audit.json` | Audit fields, expected tags and placeholder definitions. |
| `configs/data_preparation/export.json` | Export review requirement, source exclusions and optional article-label selection. |
| `configs/data_preparation/splits.json` | Selection mode, seed, split ratios, training subset sizes and source exclusions. |
| `configs/data_preparation/development_sources.csv` | Consolidated development source exclusions. |
| `scripts/audit_xml.ps1`, `scripts/make_sectionizer_batches.ps1`, `scripts/export_nl_packets.ps1` | PowerShell launchers forwarding arguments to the Python modules. |
| `scripts/make_dataset_splits.ps1` | Launcher for selection, stratified splitting and training lists. |

Luna's prompts, schema and coordination helpers stay in
`data_preparation/codex_luna_sectionizer/`. Existing batches continue to execute
their authenticated archived builder. New batches freeze the standalone XML reader;
older archives retain their original finder dependency without needing a live finder.

The audit baseline is at `data_preparation/outputs/xml_audit/20261020-baseline-v1/`.
The earlier `data/indo-law-cleaned/` container was removed. Luna's `batch.py` and
`progress.py` remain separate inside its `scripts/` folder. Prompts are grouped under
`prompts/coordinator.md` and `prompts/sectionizing.md`; the extraction guide's contents
were unchanged by the move. Coordinator revision 1.5 updates command paths only.

Completed requests, packets, reports, metadata, CSVs and code ZIPs retained their bytes.
The 11 unstarted requests in `other_001` received current paths; their original versions
and before/after fingerprints are saved once in
`outputs/other_001/01_inputs/request_paths_before_move.zip`, relative to the Luna workspace.
The central path resolver handles historical packet/CSV references. Runtime 1.2 loads
old archive member names and relocates their filesystem access without replacing ZIPs.

## Inventory and collection planning

Run commands from the project root. The corpus location is an explicit input:

```powershell
./scripts/audit_xml.ps1 --source-dir "C:\path\to\XML-corpus"
./scripts/make_sectionizer_batches.ps1 --output-dir data_preparation/codex_luna_sectionizer/batches/new_collection
```

The retained audit baseline has not been changed. The audit measures source conditions;
it does not repair text or grade legal completeness. Collection planning uses supplied
offence metadata for scheduling. It does not establish the examined article, accept
packets, or allocate experimental splits. Existing plans cannot be overwritten.

## Sectionization

Use the sectionizer's [coordinator prompt](../data_preparation/codex_luna_sectionizer/prompts/coordinator.md)
in a fresh coordinating session. The worker task selects the outer reasoning block,
each examined charge/article, and complete element discussions including Ad 1. The
final overall conclusion is excluded. Exact line/column spans handle boundaries
inside the same physical XML line.

The builder keeps translation targets in `passages`, setup in `context`, and references
the article/element hierarchy in `analyses`. Status `succeeded` means a mechanically
valid candidate awaiting content review. Only `not_run` rows can resume automatically.

## Export a packet collection

The exporter accepts one or more explicit batch directories, including an existing
`run_001` directory when that is where `batch.json` resides:

```powershell
./scripts/export_nl_packets.ps1 --dataset-id theft_candidates_v1 --batch-dir data_preparation/codex_luna_sectionizer/outputs/theft_001/run_001 --batch-dir data_preparation/codex_luna_sectionizer/outputs/theft_002 --review-policy allow_pending
```

This command illustrates a pending-review candidate export. It has not been executed
as part of the refactor. Review status remains explicit in its manifest and report.
The default policy is stricter: `require_accepted`, so unreviewed candidates are excluded.
To supply review decisions, use `--review-csv <project-relative-path>`:

```csv
packet_id,decision,notes
<XML-ID>,accepted,Reviewed article and element boundaries against the XML
```

Decisions are `accepted`, `rejected` or `pending`, with one row per packet ID. The
exporter records the supplied review file and fingerprint; it does not perform the
content review or infer acceptance from model capability. Under `allow_pending`,
rejected candidates still remain excluded.

Export v1.1 also reads the reference XML audit (`--audit` can select a saved snapshot).
Each included packet is joined to its original corpus source and matching fingerprint.
Its supplied offence category and theft/other-known/unknown group are saved in the
manifest and `index.csv`, without changing packet bytes. The audit reference counts
are pinned separately from available exported counts. Categories are not inferred
from batch names or legal conclusions.

For each supplied batch, the exporter checks progress against frozen assignment order
and authenticates the code archive. It then requires a successful report, matching
packet identity/path, finished worker metadata when present, and current source hash
and exact-slice verification. Explicit source exclusions, review policy and optional
article-label selection are applied separately. All rows receive a decision.

The default exclusion list contains 163 known development sources. It was consolidated
from the archived 79-source inspection list, manual manifests, and the 15/100-case
sectionizer development CSVs. Existing corpus collection lists are unchanged; this
exclusion takes effect at export. No text-damage threshold is applied implicitly.

`article_labels_any` defaults to an empty list, which imposes no article restriction.
If populated, it matches complete labels in `analyses[].articles`, ignoring case and
whitespace differences only. It is not a legal citation normalizer or a substring
search for `362`. A matched packet is copied whole; other analyses are not removed.
Article-specific derivatives and more sophisticated filtering remain later work.

## Read the export

```text
data/nl_packets/<dataset_id>/
  packets/<XML-ID>.json       exact packet copies; present when any qualify
  manifest.json              translation manifest and preparation/review references
  index.csv                  packet paths, supplied categories and review status
  selection.csv              one inclusion/exclusion decision per input row
  summary.json               policy, input fingerprints, counts and completion status
```

Source links still reference Luna's retained XML snapshots. Packet text and bytes
are unchanged. Repeated cases across supplied batches are rejected so the researcher
must choose an attempt explicitly. Input-batch changes during inspection are rejected.
An existing dataset ID cannot be overwritten; a failed export retains a failed summary.
An empty export still records its exclusions and is not usable as a translation manifest.

The exporter does not assign train/validation/test membership or generate SR. The
separate splitting command consumes an exported pool. Silver SR remains a peer collection.

## Choose a dataset composition

All packets remain in the exported pool. The split command selects IDs and paths;
it does not create category folders or copy packets. Selection happens before splitting,
so train/validation/test are stratified over the chosen mixture.

| Mode | Selection |
| --- | --- |
| `theft_only` | All available theft cases, or `--base-count N`. |
| `theft_plus_other` | A theft base plus `--other-count N` extra cases distributed according to reference non-theft proportions. Theft has no proportional quota. |
| `all` | Every eligible exported case within the chosen known/unknown scope. |
| `proportional` | The entire selection follows reference proportions, including theft. `--total-count N` requests a size; omitted means the largest feasible rounded selection. |

Known categories are included by default. `--include-unknown` adds unknown classification
in the applicable modes, and its reference weight then joins the denominator. In
`theft_plus_other`, theft is excluded from the extra-case denominator as well.

If narcotics is 50% of the chosen non-theft reference population, an extra budget of
100 allocates 50 slots to it; the theft base is unchanged. In `proportional` mode, a
50% share instead applies to the entire selection, even when the available pool is
theft-heavy. Reference weights come from the pinned parsed XML audit, not the order
in which batches were processed. Labels remain supplied metadata, not verified law.

Largest-remainder allocation with alphabetical ties makes integer quotas sum to the
requested total. Seeded draws within categories sample without replacement. An
unavailable quota raises an error with required/available counts. `--shortage shrink`
chooses the largest feasible smaller allocation without filling gaps with another
category. Automatic proportional size uses that same calculation. Very small selections
can round rare categories to zero; the summary records target shares and actual counts.

## Make stratified train/validation/test lists

The editable default in `configs/data_preparation/splits.json` is seed 42, theft-only,
80% train, 10% validation and 10% test. Seed and proportions are settings, not fixed
constants in the algorithm. Example commands, not executed:

```powershell
./scripts/make_dataset_splits.ps1 --pool-manifest data/nl_packets/my_pool/manifest.json --split-id theft_v1
./scripts/make_dataset_splits.ps1 --pool-manifest data/nl_packets/my_pool/manifest.json --split-id theft_extra_v1 --mode theft_plus_other --other-count 100
./scripts/make_dataset_splits.ps1 --pool-manifest data/nl_packets/my_pool/manifest.json --split-id proportional_v1 --mode proportional --total-count 1000
```

The splitter verifies pool/packet identity and fingerprints against the audit. Repeated
judgment IDs and identical source bytes are rejected: choose one canonical packet per
judgment rather than splitting variants across roles. Development exclusions are
reapplied. Pool-v1 exports can obtain category metadata from the audit; pool-v2 exports
must agree with their pinned audit snapshot.

Stratification uses category counts in the selected data. Overall role sizes are rounded
to the requested ratios. Test quotas are allocated by category, then validation quotas
from remaining cases, with train receiving the remainder. Rounding respects capacity
and does not duplicate cases. Small categories cannot always appear in every role at
these ratios; actual per-role category counts and categories with fewer than three
selected cases are reported. Selections too small for three nonempty roles fail explicitly.

```text
data/nl_packets/<dataset_id>/splits/<split_id>/
  membership.csv               all pool cases, selection decision and role
  train.csv
  validation.csv
  test.csv
  train_<N>.csv                only for requested training sizes
  remaining_after_<largest>.csv
  summary.json                 effective config, inputs, seed and actual counts
```

CSV lists contain packet/case IDs, existing paths, packet/source fingerprints and
category metadata. The summary records config, audit, input and code fingerprints,
Python version, sampling policy and output-list fingerprints. Existing split IDs cannot
be overwritten. A failed write retains an explicitly failed summary.

## Smaller training experiments

`train_subset_sizes` defaults to an empty list: 100 and 500 were examples, not hardcoded
sizes. Edit the list or pass repeated `--train-size` options, such as `--train-size 100
--train-size 25%`. Percentages refer to the full training split and round down. Requests
outside 1..train-count fail rather than silently changing size. Equivalent requested
sizes share one output CSV.

One seeded category-interleaved training order produces approximately proportional
prefixes. Smaller lists are nested inside larger ones: `train_<N>.csv` is exactly the
first N rows of `train.csv`. The remainder excludes the largest requested subset.
Validation and test are unchanged when only these subset settings vary.

Different composition settings create distinct split plans. Their roles are not
automatically coordinated across plan IDs; within a model/training-size comparison,
reuse one plan's validation/test lists. The parent packet collection is unchanged.

## Use the saved CSVs

The batch runner and `check-packets --manifest` accept these single-split CSVs as well
as existing JSON manifests. They resolve packet metadata and check recorded packet
hashes; the batch runner then performs its normal source checks before model calls.
Use a role/subset CSV, not `membership.csv`. An empty remainder is saved normally but
cannot launch a model batch. Batch records retain the selection path/hash and role.

No split, export, training or model batch was executed while implementing these commands.
The new selection/splitting code has static inspection only; no automated tests ran.

## Refactor verification boundary

This cleanup has source inspection only. No automated tests, model calls, new audit,
collection generation or packet export were run. The archive loader and exporter need
an explicitly authorized runtime check before claiming verified execution.

The folder migration compared bytes of retained evidence and source snapshots. Those
file-integrity checks do not exercise relocated commands or establish content quality.
