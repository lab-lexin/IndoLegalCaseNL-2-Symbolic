# Corpus discovery and fresh-source inspection

The full discovery pass completed successfully. It provides a searchable candidate
inventory, but the fresh-source inspection found extraction errors that prevent
using v1 as an automatic selector of final translation inputs.

## What completed

| Observation | Count |
| --- | ---: |
| Audited sources indexed and matched by byte hash | 22,630 |
| Processing failures | 0 |
| Judgments with candidate analyses | 20,272 |
| Judgments without detected candidates | 2,358 |
| Candidate analysis blocks | 24,509 |
| Candidate element spans | 53,828 |
| Article-reference occurrences | 346,111 |

The complete source fingerprint equals the audit baseline. All generated spans
passed the extraction code's coordinate/membership checks. A direct compatibility
check also reproduced all 138 saved pilot rows across its eight judgments.
These checks establish execution consistency and traceability, not interpretation.

For supplied `pencurian` labels, 2,186 of 2,398 files had candidates and 212 did not.
These are coverage counts under the original metadata; they are not corrected
offence labels or a final theft cohort. Article-basis counts also remain candidates:
the inspection below shows that some basis links include the wrong references.

## What was inspected

The reproducible selection in [selection.json](selection.json) takes two fresh
sources from each of seven diagnostic groups, excluding the eight pilot sources.
The groups cover multiple analyses, supplied theft labels with/without candidates,
detected analyses with/without flags, and no-candidate files with/without the
expected XML reasoning tag. Fourteen distinct judgments were inspected.

[review.csv](review.csv) records a finding and source evidence for every selected
judgment. [source_previews.md](source_previews.md) contains bounded source windows;
additional XML context was read when those windows were insufficient. Review focused
on introductions, article association, headings, and boundaries. It was Codex-assisted
development triage, not independent gold annotation or a complete semantic review.
Researcher confirmation remains pending. These inspected sources must stay outside
a later held-out evaluation.

## Recurring findings

**The introduction patterns miss genuine reasoning.** In
`3983178d5e7b11c9b60acfec7e59046d.xml`, line 128 explicitly selects Pasal 362 but
ends with `yang mengandung unsur unsur`. Discussion headings follow at lines
133, 137, 145 and 147; the overall conclusion is at line 165. V1 finds no block.
Other inspected sources use abbreviated introductions, split the court cue and
article across lines, or introduce the elements without restating the article.
Some use `unsur ke 1` or written ordinals rather than `Ad 1`.

**Continuation wording can split one analysis and attach it to a nested citation.**
In `8e7268b438eb580855a0fdcb51e33c5a.xml`, line 114 selects Pasal 196. The element
definition cites Pasal 98 at line 116. Line 117 merely resumes discussion:
`menimbang bahwa terhadap unsur unsur tersebut majelis hakim mempertimbangkan
sebagai berikut`. V1 starts another block there and incorrectly takes nearby
Pasal 98 as its basis. Line 136 concludes Pasal 196. A second inspected judgment
shows the same problem within a combined Pasal 114/Pasal 196 analysis.

**An element reference is sometimes mistaken for a new heading.** In
`d05fc73a63fd6287cd56f693d9dbf875.xml`, line 104 is an actual heading:
`ad 2 unsur mengambil barang sesuatu`. Line 110 is its conclusion:
`menimbang bahwa dari uraian pertimbangan tersebut diatas dengan demikian unsur
ad 2 ini telah terpenuhi menurut hukum`. V1 emits the `ad 2` within that conclusion
as another heading. It produces 12 spans for six actual numbered discussions.

**Every citation on an introduction line is not necessarily an examined basis.**
In `83cb28c53c44da2324bb18f86211be69.xml`, line 187 lists several charge alternatives
and then explicitly selects Pasal 355 ayat 1 jo Pasal 55 ayat 1 ke 1. V1 assigns
all citations on that long line as the block's basis. The same source has an
unnumbered `ad unsur ...` heading at line 203 and an overall conclusion split
across lines 208–209.

**The first overall conclusion is not always the end of relevant reasoning.**
In `5a332a7c9451f24925b70b87b3af6537.xml`, v1 ends the Pasal 374 analysis at line 301.
Lines 302–309 continue with a defence disputing particular elements and the court's
response. This continuation requires an explicit packet-selection policy. An
unflagged detection therefore does not establish complete reasoning coverage.

**Repeated material and late recognised headings can create excessive spans.**
In `d3d70fe8f5d65cf19af91bfa8c4ca3f0.xml`, a block starting at line 171 extends
through line 372. Inline headings at 173/177 are missed; the first recognised heading
is at 348, so the earlier closing at 188 is skipped. The span absorbs later repeated
narrative/analysis material. This needs document-level review rather than treating
the two emitted blocks as a clean reconstruction of the charge structure.

**Some sources genuinely provide no detailed reasoning to extract.**
The complete 50-line XML `cff233d6b1031bbd6423346b13a4f7fe.xml` labels itself
`petikan` and supplies legal references and the operative verdict, without detailed
element discussions. A no-candidate result is consistent with that supplied text.
It says nothing about what the complete judgment may contain.

## Status of this historical discovery

This records the source findings that motivated the current finder. The old extraction
implementation has been replaced; the useful discovery tables and source evidence
remain. See [current source review](../../source_review.md) for the resulting behavior
and unresolved limitations. These discovery counts are not accuracy measurements.
