# Data preparation: XML to NL packets

The output is a source-linked packet collection that translation can consume. The
audit and Luna sectionizer are the active preparation route. The older regex finder
and development material are archived under root-level `deprecated/`.

## Current theft collection

**10 November checkpoint:** actual translation-input validation retained 2,070 of
2,208 exported candidates and excluded 138 for `expected_string` in prepared input.
All 138 have null element headings. The new seed-42 80/10/10 allocation is
1,656 train / 207 validation / 207 test. Each held-out role has 100 selected and
107 remainder cases. Rejected packets are retained separately in `packets/excluded/`
and never enter the experiment CSVs. Packet contents remain unchanged.

The active sequence is **export -> input-validator screening -> 80/10/10 split ->
select 100 validation/test cases**. This establishes current input compatibility,
not correct legal boundaries or successful model output. See
[packet screening](#screen-exported-packets-before-splitting) below.

The earlier allocation and two 50-case test lists are archived in
`deprecated/data_preparation/theft_v1_before_screening_20261110.zip`. Earlier regex
warning reports and their implementation are archived in
`deprecated/data_preparation/theft_v1_pattern_screening_20261110.zip`.
Sectionizer evidence and saved model runs retain their original artifacts.

See [EXPERIMENT_RUN_LOG.md](EXPERIMENT_RUN_LOG.md) for historical batch counts,
the executed export/split commands and comparison-launcher usage.

The active export recipe is `configs/data_preparation/theft_export.json`. It pins
all ten completed theft batches, the existing development exclusions and the audit
category `pencurian`. Category membership comes from audited source metadata rather
than the output folder name. Other categories are exported separately.

From the project root, use either launcher:

```powershell
./scripts/export_nl_packets.ps1 --config configs/data_preparation/theft_export.json
```

```bash
python -B -m data_preparation.export --config configs/data_preparation/theft_export.json
```

The recipe writes `data/nl_packets/theft/v1/`. It deliberately uses `allow_pending`:
included packets passed execution, source-copy and scope checks, but their content
review remains pending. It does not turn successful sectionization into human
acceptance. The summary records the exact configuration, policies, batch/audit
fingerprints and inclusion/exclusion counts. Unfinished batches are refused.

The authorized 9 November export considered 2,398 assigned cases and included 2,208
theft candidates. Exclusions were 102 development sources, 45 failed cases, 23 skipped
cases and 20 cases lacking a worker finish timestamp. The latter are retained in
their batches; they are not classified as bad packet content. All exported entries
have pending content review. The manifest contains no repeated source hashes.
The export completed through the real filtering/source-check path; no model calls
or separate automated tests were run.

The old `preparation_check_20261028` collection is retired. Export never overwrites
an existing version; use a new `dataset_id` when changing the input batches or policy.
Rebuilding a removed version from unchanged inputs reproduces packet membership
and bytes; timestamps are execution metadata and will differ.

The full train/validation/test lists are saved in `theft/v1/splits/`. Category
stratification reduces to a seeded whole-judgment split in this theft-only collection.
No length stratification or small training subsets were added; `train_subset_sizes`
remains empty. Content review remains pending.

The active holdout recipe `configs/data_preparation/theft_holdouts.json` selects 100
validation and 100 test cases from the new 207-case roles, using seed 42. Each packet
exists once under its role, selected/remainder, or excluded folder. The 107-case
remainders stay held out. Use `splits/validation_100.csv` and `splits/test_100.csv`
for active evaluation inputs; the full role CSVs retain all 207 cases each.

After the ordinary full split, apply that recipe with:

```powershell
python -B -X utf8 scripts/select_holdouts.py --config configs/data_preparation/theft_holdouts.json
```

`data_preparation/holdouts.py` owns this operation. It records input fingerprints,
selection settings, counts and updated list hashes in `splits/summary.json`. Repeating
an unchanged completed recipe checks file integrity and returns `already_complete`;
a different recipe is refused rather than silently changing the evaluation sample.
For a filtered allocation, its full role lists cover the allocated cases; excluded
packets remain in membership as unassigned and cannot enter the selected holdouts.

```text
Supplied XML
  -> inventory source conditions
  -> plan collection batches
  -> Luna selects reasoning; Python builds candidate packets
  -> apply export policy
  -> NL packet collection
  -> actual translation-input validation and exclusion
  -> seeded selection and stratified case-level splits
  -> experiment-specific selection (separate execution boundary)
```

## Screen exported packets before splitting

`data_preparation/screening.py` v2 reads an exported pool; `scripts/screen_nl_packets.py`
is its thin launcher. It calls the existing checks directly, with no duplicated regex
rules, prompt compilation or model requests:

```powershell
python -B -X utf8 scripts/screen_nl_packets.py --pool-manifest data/nl_packets/theft/v1/manifest.json
```

Two files are written in the collection's `screening/` directory:

- `packets.csv`: every packet, its fingerprint, included/excluded decision and original
  validator error records. Paths describe the pre-allocation input snapshot; use
  the pool's current `index.csv` or manifest to find files after allocation.
- `summary.json`: validator identities/code fingerprints, pool/report fingerprints,
  validation mode, decisions and error counts.

| Validator | Checks |
| --- | --- |
| `packets.check_packet()` | Source availability/hash, coordinates, exact copied text and unique slice IDs. |
| `packets.translator_input()` | Nonempty reasoning passages, nonblank string text/IDs and record shapes. |
| `translation.shared.prepared.select_prepared_input()` | Prepared analysis/element types, unique scope IDs, label types, membership, ordering, nonoverlap and complete analysis coverage. |

Screening uses strict validation and stops at the first failed layer for each packet.
Source checking can return multiple errors; the prepared validator normally raises
its first error. Unexpected validator exceptions are distinguished from known rule
failures. A successful packet receives `included`; a failed packet receives `excluded`.
This is independent of human content-review status. It does not classify legal
elements, repair text, or reject every empty element list. Empty element lists and
blank string headings remain acceptable when the real validator allows them; null
headings currently fail. `_unk_` and short passages are not separately filtered.

Use `--replace` to regenerate screening on an unsplit pool explicitly. Existing splits
must be reset before changing screening. The splitter refuses old-format, modified,
incomplete or stale screening, including changed validator code. Excluded packets
receive `packet_screening_excluded` in membership and move to `packets/excluded/`;
their logical role remains unassigned. Collections without screening retain their
previous behavior. Original packets are retained; only passing cases enter split CSVs.

`data_preparation/reset_splits.py` performs the explicit rollback used here. It checks
packet fingerprints, backs up all allocation lists and pool metadata to a new ZIP
under `deprecated/`, and restores the export's flat paths. It refuses occupied
destinations and rolls ordinary operation failures back. It does not rerun export or
sectionization. The reset record is in the pool's `summary.json`.

## Follow the files

| File | Responsibility |
| --- | --- |
| `data_preparation/audit.py` | Inventory parseability, metadata, section conditions, damage markers and duplicates. |
| `data_preparation/xml_source.py` | Read XML while preserving original text offsets and tags; shared by new Luna builders. |
| `data_preparation/paths.py` | Resolve known historical paths to relocated artifacts while retaining their contents. |
| `data_preparation/collection.py` | Make seeded source CSVs from the audit; theft, other known categories, then unclassified. |
| `data_preparation/export.py` | Select and copy packets under a recorded review/scope policy; never change sectionizer outputs. |
| `data_preparation/screening.py` | Run existing source and translation-input validators; record actual pass/fail exclusions. |
| `data_preparation/reset_splits.py` | Archive allocation metadata and restore unchanged flat export paths when explicitly requested. |
| `data_preparation/catalog.py` | Join packet sources to audit categories and pin corpus reference counts. |
| `data_preparation/sampling.py` | Deterministic quota rounding, seeded draws and stratified ordering. |
| `data_preparation/splits.py` | Select a dataset composition, stratify whole cases and write split/subset CSVs. |
| `data_preparation/holdouts.py` | Select active held-out cases and organize selected/remainder folders while retaining original roles. |
| `configs/data_preparation/audit.json` | Audit fields, expected tags and placeholder definitions. |
| `configs/data_preparation/export.json` | Export review requirement, source exclusions and optional article-label selection. |
| `configs/data_preparation/theft_export.json` | Reproducible theft batch list, category scope, output version and explicit review policy. |
| `configs/data_preparation/splits.json` | Selection mode, seed, split ratios, training subset sizes and source exclusions. |
| `configs/data_preparation/theft_holdouts.json` | Fixed 100-case validation/test selection and seed for the current theft dataset. |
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
The central path resolver handles historical packet/CSV references. Runtime 1.3 loads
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

Use `--config` for a saved recipe. It cannot be combined with explicit export
arguments. The recipe specifies `format_version`, `dataset_id`, `collection`,
`categories_any` and `batch_dirs`, with optional `policy`, `audit`, `review_csv` and
`review_policy`. A named collection requires a nonempty category filter.

The exporter also accepts one or more explicit batch directories, including an existing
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
data/nl_packets/<collection>/<dataset_id>/
  packets/<XML-ID>.json       exact packet copies; present when any qualify
  manifest.json              translation manifest and preparation/review references
  index.csv                  packet paths, supplied categories and review status
  selection.csv              one inclusion/exclusion decision per input row
  summary.json               policy, input fingerprints, counts and completion status
```

Source links still reference Luna's retained XML snapshots. Packet text and bytes
are unchanged. Repeated cases across supplied batches are rejected so the researcher
must choose an attempt explicitly. Input-batch changes during inspection are rejected.
The older explicit CLI without `--collection` retains its flat output location;
new category-specific exports use the named collection layout above.
An existing dataset ID cannot be overwritten; a failed export retains a failed summary.
An empty export still records its exclusions and is not usable as a translation manifest.

The exporter does not assign train/validation/test membership or generate SR. The
separate splitting command consumes an exported pool. Silver SR remains a peer collection.

## Choose a dataset composition

All packets remain in the exported collection. Selection happens before splitting,
so train/validation/test are stratified over the chosen mixture. The splitter moves
each packet into its role folder and updates the pool manifest/index and CSV paths.
It creates no duplicate packet copies. Unselected packets go to `packets/unassigned/`
when a composition excludes part of an exported pool.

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
./scripts/make_dataset_splits.ps1 --pool-manifest data/nl_packets/my_pool/manifest.json
./scripts/make_dataset_splits.ps1 --pool-manifest data/nl_packets/another_pool/manifest.json --mode theft_plus_other --other-count 100
./scripts/make_dataset_splits.ps1 --pool-manifest data/nl_packets/proportional_pool/manifest.json --mode proportional --total-count 1000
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
data/nl_packets/<collection>/<dataset_id>/
  packets/
    train/<packet_id>.json
    validation/<packet_id>.json
    test/<packet_id>.json
  splits/
    membership.csv             all pool cases, selection decision and role
    train.csv
    validation.csv
    test.csv
    summary.json               effective config, inputs, seed and actual counts
```

CSV lists contain packet/case IDs, existing paths, packet/source fingerprints and
category metadata. The summary records config, audit, input and code fingerprints,
Python version, sampling policy and output-list fingerprints. One collection has one
fixed allocation; an existing `splits/` directory cannot be overwritten. A different
allocation requires a separate dataset version. A failed write retains a failed summary.

## Smaller training experiments

The following subset-writing options remain available for older workflows. The active
theft preparation leaves them disabled and reserves subset selection for experiments.

`train_subset_sizes` defaults to an empty list: 100 and 500 were examples, not hardcoded
sizes. Edit the list or pass repeated `--train-size` options, such as `--train-size 100
--train-size 25%`. Percentages refer to the full training split and round down. Requests
outside 1..train-count fail rather than silently changing size. Equivalent requested
sizes share one output CSV.

One seeded category-interleaved training order produces approximately proportional
prefixes. Smaller lists are nested inside larger ones: `train_<N>.csv` is exactly the
first N rows of `train.csv`. The remainder excludes the largest requested subset.
Validation and test are unchanged when only these subset settings vary.

Within a model/training-size comparison, reuse the same frozen validation/test lists.
Do not reallocate packets to make a smaller experiment. A different composition or
allocation requires a separate dataset version with explicitly coordinated memberships.

## Use the saved CSVs

The batch runner and `check-packets --manifest` accept these single-split CSVs as well
as existing JSON manifests. They resolve packet metadata and check recorded packet
hashes; the batch runner then performs its normal source checks before model calls.
Use a role/subset CSV, not `membership.csv`. An empty remainder is saved normally but
cannot launch a model batch. Batch records retain the selection path/hash and role.

No split, export, training or model batch was executed while implementing these commands.
The new selection/splitting code has static inspection only; no automated tests ran.

## Original refactor verification boundary

The original cleanup had source inspection only. No automated tests, model calls, new audit,
collection generation or packet export were run. The archive loader and exporter need
their own runtime evidence. The current theft export above supplies later exporter
execution evidence; it does not establish semantic correctness or split execution.

The folder migration compared bytes of retained evidence and source snapshots. Those
file-integrity checks do not exercise relocated commands or establish content quality.
