# Fixed-rule source review, 2026-10-21

**Decision: refine the recurring format failures before automatic passage selection.**
The finder retrieves useful passages, but this sample does not support exporting
unreviewed article/element packets. The existing manual/reviewed path remains usable.

## Method and scope

Seven files were selected reproducibly, one from each diagnostic group in the earlier
full-corpus discovery, excluding all 29 prior development sources. Groups are based
on older discovery results, not outputs of the current finder. This is a deliberately
varied diagnostic sample, not a random corpus sample or an accuracy benchmark.

The reviewer inspected source reasoning regions and recorded [reference.json](reference.json)
before running the current finder. [selection.json](selection.json) records the
reference hash, chronology, sample protocol and unchanged rule/code hashes. All three
conditions were required for use as-is: correct legal basis, complete relevant core
reasoning without wrongly assigned text, and source-faithful element divisions.
Unheaded discussion and shared conclusions were noted rather than given invented headings.
This was Codex-assisted inspection, not independent gold; researcher confirmation is pending.

The finder then ran on those seven files. All matched their audit hashes and completed
normal source-coordinate checks. No rules were changed, no automated tests were run,
and no model API was called. This was an actual bounded data-processing/review run.

## Results in this sample

| Observation | Count |
| --- | ---: |
| Source files inspected | 7 |
| Core analyses identified in the source-first reference | 10 |
| Current candidate blocks | 8 |
| Reference analyses located, at least partly | 6 |
| Reference analyses missed | 4 |
| Extra candidates that are overall conclusions | 2 |
| Complete core analyses usable as-is under the three criteria | 2 |
| Whole source selections usable as-is | 1 |

These are descriptive review counts, not population precision/recall. Four files have
partial useful extraction, two have no detected analysis despite source reasoning,
and one satisfies all three conditions. The reference contains reviewer decisions;
the source and evidence lines remain available for researcher correction.

| Source | What works | What needs correction |
| --- | --- | --- |
| Rembang 43/2013 | Both 310(4) and310(3) legal bases and core text found | Second element's inline transition missed; cumulative conclusion becomes extra a3 |
| Sidoarjo 178/2017 | Correct 363(1)ke4 and full block across XML tags | All four `1 unsur ...` discussion headings missed |
| Purwokerto 145/2011 | — | Entire 365jo55 analysis missed; introductory `unsurunsurnya` is joined |
| Cianjur 83/2017 | Correct 363(1)ke1 dan ke4 and five element divisions | Overall conclusion becomes extra a2, detached from its article block |
| Bangkalan 261/2019 | Selected112(1), full block, and both divisions match | No correction needed for the scoped extraction |
| Bangil 255/2016 | — | Entire112(1) discussion missed; misspelled introduction and unheaded first discussion |
| Sumedang 123/2013 | Third374jo64 analysis and its three divisions found | First378 and second372 missed; second charge's conclusion included in third block |

[source_review.csv](source_review.csv) records the decisions and exact source/output
evidence for every file. [manifest.json](manifest.json) reproduces the seven-file input.

## What the findings justify

The successful article links, correct cross-tag retrieval, and recognised headings
support retaining the deterministic finder. The failures justify a focused refinement
of general formats, followed by another separately selected review:

1. Distinguish an overall conclusion from a new element-analysis introduction.
   The current introduction prefix can stop at `yaitu`, before later words establish
   that the sentence concludes an existing analysis. Rembang278 and Cianjur190 show this.
2. Recognise number-before-unsur headings and explicit inline transitions while
   preserving genuine unheaded discussion. Sidoarjo259/263/271/275 and Rembang249 show this.
3. Handle joined/misspelled introduction forms and charge starts that share the previous
   matching window. Purwokerto276, Bangil114, and Sumedang234/263/280 show the limitation.

These are observed failure classes for the next discussion, not changes made during
this review. Do not add case IDs, expected element counts, or file-specific boundaries
to the rules. Unclear text can remain subject to manual passage selection rather
than expanding rules indefinitely.

This review checks data preparation. It does not evaluate NL→SR fidelity, legal
correctness, or a final Pasal362-only cohort; no fresh Pasal362-only case was selected.
The seven files now join the development exclusion manifest, for36 inspected sources.
No full-corpus run, automatic packet export, or translation experiment was performed.

## Generated candidate locations

The following is the extraction's original generated overview; source-review decisions
above and in the CSV distinguish its candidates from usable selections.

### Candidate overview

These are rule-generated candidates, not reviewed labels or a benchmark. All candidates still need semantic and boundary review. Source-coordinate checks only establish traceability.

| Case | Candidate legal basis | Source lines | Element numbers | Flags |
| --- | --- | --- | --- | --- |
| PN Rembang 43/Pid.Sus/2013 / a1 | UU 22/2009: 310 ayat 4 | 214–241 | 1, 2, 3 | source_tag_differs_from_pertimbangan_hukum |
| PN Rembang 43/Pid.Sus/2013 / a2 | UU 22/2009: 310 ayat 3 | 242–277 | 1, 3 | source_tag_differs_from_pertimbangan_hukum, nonconsecutive_element_numbers, intro_list_and_discussion_counts_differ |
| PN Rembang 43/Pid.Sus/2013 / a3 |  | 278–279 |  | analysis_basis_unresolved, end_boundary_needs_review, source_tag_differs_from_pertimbangan_hukum, no_element_headings_detected |
| PN Sidoarjo 178/Pid.B/2017 / a1 | KUHP: 363 ayat 1 ke 4 | 254–278 |  | source_tag_differs_from_pertimbangan_hukum, crosses_original_xml_sections, no_element_headings_detected |
| PN Cianjur 83/Pid.B/2017 / a1 | KUHP: 363 ayat 1 ke 1 dan ke 4 | 157–189 | 1, 2, 3, 4, 5 | end_boundary_needs_review |
| PN Cianjur 83/Pid.B/2017 / a2 |  | 190–190 |  | analysis_basis_unresolved, end_boundary_needs_review, no_element_headings_detected |
| PN Bangkalan 261/Pid.Sus/2019 / a1 | UU 35/2009: 112 ayat 1 | 158–188 | 1, 2 | source_tag_differs_from_pertimbangan_hukum |
| PN Sumedang 123/Pid.B/2013 / a1 | KUHP: 374; KUHP: 64 ayat 1 | 279–299 | 1, 2, 3 | end_boundary_needs_review, source_tag_differs_from_pertimbangan_hukum |

## Inspect the element boundaries

### PN Rembang 43/Pid.Sus/2013

Source: `f9d07b3503b18b45d40262b00e599216.xml`. Status: `indexed`.

- `a1_e1`: lines 219:0–221:739; unsur kesatu setiap orang
- `a1_e2`: lines 222:0–223:769; unsur kedua yang mengemudikan kendaraan bermotor
- `a1_e3`: lines 224:0–240:97; unsur ketiga yang karena kelalaiannya menyebabkan kecelakaan lalu lintas yang mengakibatkan orang lain meninggal dunia
- `a2_e1`: lines 247:0–250:769; unsur kesatu setiap orang
- `a2_e2`: lines 251:0–276:289; unsur ketiga yang karena kelalaiannya mengakibatkan kecelakaan lalu lintas dengan korban luka berat

### PN Sidoarjo 178/Pid.B/2017

Source: `86454159dc19534ff235663bec15678e.xml`. Status: `indexed`.


### PN Purwokerto 145/Pid.B/2011

Source: `52e6be6b5d1c3d93ea0c266db87822ac.xml`. Status: `indexed`.


### PN Cianjur 83/Pid.B/2017

Source: `32b5134a8838edf727f7af2495ea5309.xml`. Status: `indexed`.

- `a1_e1`: lines 164:0–168:152; ad 1 unsur barangsiapa
- `a1_e2`: lines 169:0–177:134; ad 2 unsur mengambil sesuatu barang berupa hewan
- `a1_e3`: lines 178:0–180:752; ad 3 unsur yang sama sekali atau sebagian kepunyaan orang lain
- `a1_e4`: lines 181:0–185:1508; ad 4 unsur dengan maksud akan memiliki barang itu dengan melawan hak
- `a1_e5`: lines 186:0–189:252; ad 5 unsur yang dilakukan oleh dua orang secara bersama sama atau lebih

### PN Bangkalan 261/Pid.Sus/2019

Source: `3e9f4b0bbc8f0f7ea8df3fc0eedc7c0b.xml`. Status: `indexed`.

- `a1_e1`: lines 162:0–165:329; ad 1 unsur setiap orang
- `a1_e2`: lines 166:0–187:229; ad 2 unsur tanpa hak atau melawan hukum memiliki menyimpan menguasai atau menyediakan narkotika golongan i bukan tanaman

### PN Bangil 255/Pid.Sus/2016

Source: `9c0b01ff7b03e8e7cd8aedc3cd71bfb5.xml`. Status: `indexed`.


### PN Sumedang 123/Pid.B/2013

Source: `5c09cad19f75609c95ea56691b799bd4.xml`. Status: `indexed`.

- `a1_e1`: lines 284:0–285:592; ad 1 unsur barang siapa
- `a1_e2`: lines 286:0–291:622; ad 2 unsur dengan sengaja memiliki dengan melawan hak suatu barang yang sama sekali atau sebagian termasuk kepunyaan orang lain dan barang itu ada dalam kekuasaannya bukan karena kejahatan perbuatan tersebut dilakukan oleh orang yang memegang barang itu berhubungan dengan pekerjaannya atau jabatan tanya atau karena ia mendapat upah
- `a1_e3`: lines 292:0–299:276; ad 3 unsur melakukan beberapa perbuatan meskipun masing masing merupakan kejahatan atau pelanggaran ada hubungannya sedemikan rupa sehingga harus dipandang sebagai satu perbuatan berlanjut

