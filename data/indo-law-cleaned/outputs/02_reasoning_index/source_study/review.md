# Thirty-case source study

The source observations support searching across XML tags, locating the court's
stated article analysis, and preserving its actual discussion divisions. They also
show which parts of the current finder need refinement or manual review.

## Sample and procedure

We randomly selected 30 original XMLs without replacement from 22,594 audited paths:
the 22,630-file corpus minus 36 previously inspected development sources. Selection
used sorted paths and `random.Random(seed).sample`, with seed
`indo-law-source-study-20261021`. No offence, section condition, or finder output
filtered the pool. Every selected file was retained, including the petikan.

Source-only cue overviews guided structural reading; unclear regions were expanded.
Locations, stated legal bases, discussion starts, conclusions and source problems
were recorded before running the unchanged finder. This was Codex-assisted review,
not independent legal annotation. Researcher confirmation remains pending.

## What the original sources contain

| Observation | Files |
| --- | ---: |
| Reasoning in `fakta` or `fakta_hukum`, without `pertimbangan_hukum` | 12 |
| Core inside `pertimbangan_hukum`, but that tag also includes “mengadili” | 3 |
| Core located inside `pertimbangan_hukum`; full section correctness not certified | 14 |
| Petikan without detailed element reasoning | 1 |

The displaced analyses comprise five in `fakta` and seven in `fakta_hukum`.
There are 30 identified analysis units across 29 files; one file supplies only a
partial discussion. Madiun examines an unproved primary charge and then a subsidiary
charge, explicitly reusing earlier reasoning. Missing source material is not filled in.

Seventeen files have inline or wrapped discussion starts. Twenty-six use Ad-family
forms, including `a d`, wrapped markers and `add`. Other forms include `tentang unsur`,
`unsur ke`, and number-before-`unsur`; families overlap. Combined discussions, repeated
or skipped numbers, and explicit omission of `barangsiapa` also occur. A fixed element
count or fixed numbering scheme would misrepresent these sources.

## How those observations justify the code

| Source evidence | Required behavior | Current component |
| --- | --- | --- |
| 12 analyses outside the expected tag; 3 present tags include disposition text | Search all textual sections and retain original tag evidence | `read_source`, `Source.tags`, `build_index` |
| Explicit article/element introductions and selection among alternatives | Associate an analysis with the stated or selected legal basis | `find_articles`, `find_introductions` |
| Joint bases and separate charge analyses | Keep analysis blocks; do not split every citation into another analysis | blocks and `basis_articles` |
| 17 files with inline/wrapped starts and several heading families | Use character positions and source-native divisions | `Source.anchor`, `find_headings` |
| Conclusions, rejected charges, continuations and stopping decisions | Preserve relevant endings and flag uncertain boundaries | `boundaries` and review evidence |
| Partial sources, inconsistent citations and petikan | Keep source limitations visible and preserve original text | inventory and review records |

Regex is a practical, inspectable, reproducible baseline for recurring surface forms.
These observations justify its use as a candidate locator. They do not establish
optimality or complete automatic recovery of legal-discourse structure.

## Comparison with the unchanged finder

All 30 files matched audit hashes and completed normal source-coordinate checks.
The finder emitted 30 candidate blocks and 89 element spans in 28 files. The two
no-candidate files were the petikan and one missed genuine analysis. Counts alone
are not precision/recall: some detected files contain missing or misassigned text.

| Source-level comparison | Files |
| --- | ---: |
| Scoped core structure matches recorded source observations | 12 |
| Located text needs refinement or manual repair | 15 |
| Genuine analysis missed | 1 |
| Source citation conflict requires selection review | 1 |
| No detailed reasoning supplied; no candidate fits that source | 1 |

A structural match does not certify OCR quality, legal correctness, full-section
extraction, or final translation-packet readiness. Faithfully retained source numbering
errors are distinguished from extraction errors. These are development judgments.

## What needs refinement, and why

**Introduction and conclusion context.** Kebumen's conditional sentence at line 253
(`jika … semua unsur … maka …`) ends the block prematurely, losing elements 2–3.
Ungaran's overall conclusion becomes an extra analysis. In Sidoarjo 398/2015, the
first introduction-like match occurs in a doctrinal preface before the actual article;
the single-match search misses the later genuine introduction. Kediri and Madiun
also retain overall charge conclusions inside their last element spans.

**Heading grammar and attachment.** All seven `add` headings in Indramayu are missed.
Kepanjen's number-before-`unsur` discussions are missed after its first wrapped Ad
marker. Ungaran's `tentang unsur ke N` forms produce null-number and false headings.
Blora and Batang show that words before an Ad marker can belong to its title: counting
the markers correctly still assigns those words to the wrong discussion.

**Citation grammar and source ambiguity.** Observed losses include `jo 55` without
a repeated `pasal`, compact `ke 4 5` and `ke 1 3 4`, the `uuri` abbreviation, and
the separated letter in `76 d`. Bale Bandung 680/2018 itself changes article qualifiers
between introduction and conclusion. Preserve citation evidence and uncertainty;
do not silently repair the law.

These three observed failure classes justify the next refinement discussion.
No finder rules changed during this study. Manual selection remains appropriate
for source-limited or ambiguous cases.

## Saved evidence and limits

- [source_review.csv](source_review.csv): the single 30-case table, with source
  observations, exact evidence and subsequent finder findings.
- [selection.json](selection.json): sampling protocol, original exclusion snapshot,
  source-first records, timestamps and frozen code/configuration hashes.
- [finder/review.md](finder/review.md): generated locations; the folder also contains
  candidate CSVs and original processing metadata.

Two post-run source clarifications are recorded openly: source 20's stopping sentence
95 extends its initial core endpoint 94, and source 1's intro list has detached/merged
numbers. The pre-run observations remain saved. Core scope differs from all judicial
reasoning: source 30's responsibility discussion at 268–270 remains noted separately.

All 66 inspected sources are now development exclusions. This was a random development
study across the remaining corpus, not a Pasal 362-only cohort or a held-out translation
evaluation. Original XMLs remain unchanged. No automated tests, model calls, full-corpus
finder run, corrected XML export or final packet export were performed.

## Suggested methods wording

We drew a reproducible random development sample of 30 original IndoLaw XML files,
excluding previously inspected sources. We reviewed the location and organisation of
judicial reasoning across the original section annotations and recorded source evidence.
Recurring article-introduction, discussion-heading and conclusion forms motivated a
deterministic, source-linked candidate locator. We compared its fixed-rule outputs
with the recorded structural observations and distinguished extraction errors from
source limitations. These observations guided development rather than measuring final
translation performance on held-out judgments.
