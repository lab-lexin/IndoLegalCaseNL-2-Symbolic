# IndoLaw preparation: start with the XML quality baseline

This folder holds the reusable dataset-preparation pipeline and its saved outputs.
The first implemented stage profiles every supplied XML document. It preserves the
source files and includes all criminal categories; later experiments choose their
own cases and passages from that foundation.

```text
01 XML audit                  implemented
        ↓
Full-document preparation and cleaning
        ↓
Classification review and section identification
        ↓
Experiment selection, judgment-level splits, translation packets
```

The later stages are planned. This audit does not correct text, classify cases,
repair section boundaries, select translation passages, or call a model.

## Run the first stage

Python 3.10+ and its standard library are sufficient. Run from this project's root,
passing the directory containing your preserved IndoLaw XML files:

```powershell
rtk proxy python -B -X utf8 data/indo-law-cleaned/scripts/audit_xml.py --source-dir "C:\path\to\XML-corpus"
```

The script finds `.xml` files recursively, with a case-insensitive extension check.
It does not follow directory symlinks. Unreadable directories stop discovery visibly;
unreadable files and XML parse failures each receive a document row. Eight readers
process files concurrently by default; `--workers 1` reads sequentially. Progress is
printed every 1,000 files and at completion.

Outputs default to `outputs/01_xml_audit/<UTC-run-id>/` inside this folder. An optional
`--output-dir` selects a new directory explicitly. Existing directories are refused,
and outputs must be outside the source corpus. `--config` selects a different rules
file; the default is [config/audit_v1.json](config/audit_v1.json).

## Follow the code

[scripts/audit_xml.py](scripts/audit_xml.py) keeps the stage in one standalone script:

| Function | Responsibility |
| --- | --- |
| `load_rules()` | Read and validate the versioned reference tags, fields, and placeholders. |
| `discover_xml()` | Build a stable inventory sorted by relative source path. |
| `audit_xml()` | Read/hash one source, parse its XML, and measure metadata, sections, and text. |
| `record_duplicates()` | Annotate all members of identical-file and repeated-case-ID groups. |
| `build_summary()` | Aggregate measured rows without introducing an overall quality score. |
| `main()` | Run the stages, save reports, and record execution status and provenance. |

## Read the outputs

| File | Unit and purpose |
| --- | --- |
| `xml_quality.csv` | One row per discovered XML file, including read/parse failures. |
| `section_quality.csv` | One row per direct child element of a parsed root, in source order. |
| `summary.json` | Corpus totals, flag percentages, metadata distributions, section statistics, and duplicate counts. |
| `run.json` | Completion status, configuration, source fingerprint, script hash/version, Python/parser versions, and runtime information. |

Both CSVs use UTF-8 with BOM for Excel. `source_path` is a relative path and joins the
two CSVs; the supplied case ID need not exist or be unique. Arrays and objects inside
CSV cells are JSON. An empty cell means unavailable; a measured zero remains `0`.
For list columns, `[]` means assessed with no matching issue.

Only `run.json` with `status: completed` identifies a complete audit. Individual
unreadable or malformed XML files do not make the audit itself fail: their error rows
are part of its result. Interrupted/failed runs retain available partial outputs;
start a fresh run directory to rerun. Automatic resume is not implemented.

## First saved baseline

The [2026-10-20 baseline](outputs/01_xml_audit/20261020-baseline-v1/run.json)
completed over the supplied corpus using protocol `xml-quality-v1`:

| Observation | Files |
| --- | ---: |
| Audited and successfully parsed | 22,630 |
| At least one reference section tag absent | 16,453 |
| Contains an exact `_unk_` token | 12,008 |
| Unknown `sub_klasifikasi` value | 2,067 |
| Empty document text | 2 |
| Absent or blank configured metadata attributes | 0 |
| Identical-file groups / repeated-case-ID groups | 0 / 0 |

Start with [xml_quality.csv](outputs/01_xml_audit/20261020-baseline-v1/xml_quality.csv)
and [section_quality.csv](outputs/01_xml_audit/20261020-baseline-v1/section_quality.csv).
The [summary](outputs/01_xml_audit/20261020-baseline-v1/summary.json) contains the full
distributions and denominators. Flagged conditions overlap and are not rejection rules.
An absent section tag does not establish absent reasoning; a supplied category may
still be incorrect.

During development, the five included source snapshots were audited with eight and
one reader. Their document CSV, section CSV, and summary were byte-identical. Those
temporary output folders were removed after verification; the retained output is
the full-corpus baseline above.

`_unk_` means an unknown token in the supplied corpus. The original IndoLaw
normalization process replaced tokens it could not normalize with this marker
(Nuranti et al., Section 4.2.2). For example, Wonosari's XML contains
`ukura n 18 _unk_ cmx 5 cm`. The marker does not reveal which original characters or
word were lost. The audit counts it as supplied; recovering the missing content
would require supporting source evidence, such as the original court PDF.

## Measurement definitions: protocol `xml-quality-v1`

The configuration is a reference profile of the supplied IndoLaw format, not a legal
rule or formal XML schema. No file is excluded for missing a reference tag or field.

| Measurement | Definition |
| --- | --- |
| `source_sha256` | SHA-256 of the file's exact bytes, before parsing. Available even after a parse failure. |
| `audit_status` | `parsed`, `read_error`, or `parse_error`; successful parsing does not establish content accuracy. |
| `meta_*` | Supplied root-attribute values, without correction. Unexpected attributes remain in `extra_metadata`. |
| `missing_metadata` | Configured attributes absent from the root. |
| `blank_metadata` | Present attributes whose values are empty after whitespace trimming. |
| `unknown_metadata` | Present values matching a configured placeholder after trimming/case folding. Distinct from absent/blank values. Numeric `0` is not an unknown placeholder. |
| `section_count` | Number of direct child elements, including repeated or unexpected tags. |
| `distinct_section_count` | Number of distinct direct-child tag names. |
| `missing_expected_sections` | Configured tag names absent from the direct children. This measures annotation availability, not missing judicial content. |
| `empty_sections` | Direct children with empty/whitespace-only text; listed as `index:tag`. |
| `repeated_section_tags` | Names occurring in more than one direct child; all occurrences remain in the section CSV. |
| `section_index` / `tag_occurrence` | One-based original child position / occurrence number for that tag. |
| `nested_element_count` | Descendant elements beneath a direct child. XML text nodes are concatenated in order within each section. |
| `unsectioned_text_char_count` | Non-padding text directly beneath the root, outside its direct-child elements. |
| `text_char_count` | Unicode character count after trimming outer whitespace. Section text is concatenated XML text; document text joins root text, section text, and child tails with newlines to preserve section separation. No cleaned text is exported. |
| `token_count` | Count from Python `str.split()`: whitespace-delimited tokens, not model tokens. |
| `unk_count` | Number of whitespace-delimited tokens exactly equal to the configured `_unk_` marker. Substrings are not counted. |
| `unk_per_1000_tokens` | `1000 × unk_count / token_count`, rounded to six decimals; unavailable when token count is zero. The corpus rate uses summed counts, not a mean of document rates. |
| `replacement_char_count` | Occurrences of Unicode U+FFFD in parsed text. XML encoding failures instead appear as parse errors. |
| `filename_id_match` | Whether the filename stem equals the whitespace-trimmed supplied ID, case-sensitively; unavailable for absent, blank, or placeholder IDs. |
| `duplicate_file_count` | Number of discovered files with the same byte hash, including this file. `1` means no identical peer; unavailable after a read failure. |
| `duplicate_case_id_count` | Number of parsed files with the same non-placeholder, trimmed ID, including this file. Byte contents may differ. |
| `flags` | Names of detected conditions, including text markers, metadata gaps, structural differences, and duplicate membership. They are review indicators, not a severity score. |

Unassessed fields stay unavailable after a read/parse failure. Namespace-qualified
names are preserved and compared exactly; unusual XML structure is flagged rather
than silently normalized. Category distributions retain supplied values, including
blank and placeholder values; correctness is not inferred from their presence.

Summary denominators are explicit. Flag percentages use all discovered files;
metadata and section measurements use successfully parsed files. Duplicate summaries
report groups, all files in those groups, and excess files beyond one per group.
Identical bytes and repeated IDs are separate diagnostics. Near-duplicate judgments
remain a later concern before experimental splitting.

## Reproduce and interpret a result

The source fingerprint hashes the sorted sequence of relative-path / byte-hash pairs
as UTF-8 JSON lines, with `null` for an unreadable file. `run.json` and `summary.json`
mark whether every source byte hash was available. Moving an unchanged corpus to a
different directory does not alter its fingerprint; renaming a file does.

For the same relative paths, source bytes, script, configuration, and Python/XML
parser environment, the two CSVs and `summary.json` should reproduce byte for byte,
including across reader counts. `run.json` intentionally records execution-specific
paths, timestamps, reader count, and duration. It also embeds the full configuration
and its exact-byte hash. The script hash identifies local edits even before a commit.

A short methods description is: **We deterministically profiled the preserved IndoLaw
XML corpus for parseability, metadata completeness, section annotation availability,
observable text-damage markers, and exact duplication. We retained per-document and
per-section measurements with source and processing fingerprints.**

These measurements do not establish semantic fidelity, correct section boundaries,
or correct offence labels. Joined words and unfinished sentences need later text
review; absence of `_unk_` does not imply correct text. A noisy document may contain
a useful reasoning passage, so later selection should consult section-level evidence.

The same audit can later be run on a cleaned XML derivative with the same rules.
Lower marker counts alone do not establish successful cleaning; changes must still
preserve the original meaning. The five existing manually prepared translation packets
remain a separate development input until an explicit integration step is designed.

## References

- Nuranti, E. Q., Yulianti, E., and Husin, H. S. (2022). *Predicting the Category
  and the Length of Punishment in Indonesian Courts Based on Previous Court Decision
  Documents*. Computers, 11(6), 88. [doi:10.3390/computers11060088](https://doi.org/10.3390/computers11060088).
  Sections 4.2.2–4.2.3 describe unknown-token normalization and document annotation.
- The authors' [IndoLaw repository](https://github.com/ir-nlp-csui/indo-law) documents
  the source XML format and its eleven reference section names.
- Gebru, T., et al. (2021). *Datasheets for Datasets*. Communications of the ACM,
  64(12), 86–92. [doi:10.1145/3458723](https://doi.org/10.1145/3458723).
  Its composition and preprocessing questions motivate transparent documentation;
  the particular automated measurements here are this project's design.
