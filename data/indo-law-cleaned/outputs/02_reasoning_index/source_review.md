# Source review: current reasoning finder

The current finder preserves character coordinates for inline headings and supports
matching windows spanning wrapped lines. One current implementation replaces the old
versions. The useful full-corpus discovery and latest development records are retained.

The latest [random source study](source_study/review.md) inspects 30 original XMLs
drawn from the full remaining audited population, independently of finder outcomes.
It provides one source-review CSV and an observation-to-design rationale. Twelve
sources place reasoning outside the expected tag, three present tags include a
disposition header, and 17 have inline/wrapped discussion starts. There are now 66
inspected development sources overall. The current finder stayed unchanged during
the study. These findings support its architecture and identify remaining failures;
they do not establish held-out translation performance.

## Current evidence

| Saved output | Sources | With candidates | Blocks | Element spans | Article mentions | Processing failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Current development](development/review.md) | 29 | 27 | 32 | 103 | 397 | 0 |
| [Separate fixed-rule source review](review/review.md) | 7 | 5 | 8 | 15 | 126 | 0 |
| [Random raw-XML source study](source_study/review.md) | 30 | 28 | 30 | 89 | 381 | 0 |

All 29 source files matched their audit hashes. Each normal pipeline run performed
its source-coordinate, citation and membership validations. No automated test suite,
regression test, smoke test, or model call was run. These are saved data-processing
outputs and Codex-assisted source inspections, not semantic accuracy measurements.

The first seven-source follow-up, within the original 29, was selected from v1 discovery,
excluding the original 22 development sources. Their [selection record](development/inspection/selection.json)
and [source findings](development/inspection/review.csv) are retained.
That inspection exposed further problems and informed the final revision. All 29
sources are therefore development material, not a held-out benchmark. Researcher
confirmation remains pending.

## Observable improvements

| Source situation | Current behavior in the inspected material |
| --- | --- |
| Bale Bandung's Ad 2/Ad 3 share lines with preceding text | Exact boundaries remain: Ad 2 starts at 113:64 and ends at 115:63; Ad 3 starts at 115:64. |
| Joint `263 jo 55` analysis restates a shorter citation | One block at lines 335–349 retains the originally explicit legal basis and all five discussion headings. |
| `yang mengandung unsur unsur` introduction in `3983178…` | Pasal 362 analysis at 128–165 and four actual discussion divisions are detected. |
| `terhadap unsur …` continuation after an element definition cites Pasal 98 | `8e7268…` remains one Pasal 196 block; `a30e749…` remains one combined Pasal 114/Pasal 196 block. The nested citation does not become a new basis. |
| `unsur ad 2 ini telah terpenuhi` in `d05fc73…` | Six actual numbered discussions are retained; the six conclusion references no longer become extra headings. |
| A long introduction lists alternatives and then chooses one | `83cb28…` links the selected `355 ayat 1 jo 55 ayat 1 ke 1` basis, while the other references remain article mentions. |
| Later defence reasoning after the overall conclusion | `5a332a7…` retains lines 302–313 at block level and flags the continuation; it is not assigned to the final numbered element. |
| A citation's statute wraps onto another line | `30f277…` retains the explicit `114 ayat 1` and `UU 35/2009` citation across lines 112–113. |
| `tentang unsur`, Roman `Ad I`, `unsur ke 1`, written ordinals, and `dibuktikan unsur ke N` | Recurring observed forms are recognised. Unnumbered headings retain their source wording with a null ordinal. |
| Reasoning uses `bahwa` paragraphs without repeated `menimbang` | `245e651…` is located at 95–137 with three actual divisions; it no longer acquires context from the preamble. |
| `363 ayat 1 ke 4 dan ke 5` | The conjunction and both qualifiers are preserved in `49257b…`; citation evidence remains verbatim. |
| The article is not restated near the element discussion | `9a0bbb…` retains five discussions at 90–121 with `analysis_basis_unresolved`. |

The main article and statute matching uses explicit source text. The literal source
year `2099` in `a30e749…` remains as supplied. No missing citation number is filled in.

## Limits still visible

- `455968…` has three listed elements but only two recognised discussion headings;
  the third source heading is malformed as a title followed by `add` and a wrapped
  number. `intro_list_and_discussion_counts_differ` flags it. No heading is invented.
- `216330…` contains actual heading numbers `1, 2, 2` and the incomplete citation
  `ayat 2 ke dan ke 2`. Both source conditions are preserved and flagged. Its ending
  uses a fallback boundary and also needs review.
- `d3d70…` retains four shorter source blocks rather than the earlier excessive
  171–372 span. Some primary-discussion headings, article bases and statute links
  remain unresolved. Repeated signatures are flagged for review; no automatic
  deduplication is performed.
- In `6e1d67…`, an overall closing with `telah terpenuhi semua unsur` stays inside
  the final element span. The complete block is retained with a boundary-review flag.
  Clause-level closing separation remains limited.
- `17eb424…` contains repeated judgment headers and different defendant names at
  lines 9 and 116. The two source passages are retained separately with a signature
  flag. Source identity must be reviewed before treating them as charges within one
  judgment or using the file as a split unit.
- The supplied `cff233…` and `9f812b…` files identify themselves as petikan and do not
  provide detailed element reasoning. Both remain in the inventory without candidates.
  The second also contains more than one header/defendant passage.

These observations justify retaining unresolved and review states. Source-file
identity, complete article reconstruction, and reliable final packet selection are
still separate tasks. No full-corpus v2 run or final dataset export was performed.

## Decision after the separate source review

The supplied tags and categories are unreliable, while the source often explicitly
states the selected article and its element divisions. The inspected material shows
that general wording/heading rules can recover useful passages across several styles.
This supports continuing a reviewable, deterministic finder. It does not establish
corpus-wide precision, recall, or complete automatic selection.

That source-first review is now complete. Its [case-by-case evidence](review/source_review.csv)
shows four missing core analyses and two overall conclusions emitted as extra analyses.
An otherwise complete theft block also loses all four number-before-unsur divisions.
These failures prevent treating the current output as ready-made translation packets.

The random study supplies a broader basis for the next work: context-aware
introduction/conclusion checks, source-faithful heading grammar/attachment, and citation
grammar that preserves abbreviated, compact and separated-letter forms. For example,
Kebumen's conditional sentence prematurely closes its block, and Banjarnegara's
supporting `jo55` is lost when `pasal` is not repeated. Source inconsistencies must
remain distinguishable from extraction errors. The [study evidence](source_study/source_review.csv)
documents all 30 cases. All 66 inspected files are now development exclusions;
researcher confirmation remains pending. No finder rules changed during either review.
