# Labelling guidelines

Everything under "Rules" is the text the judge (Jev or the Perplexity Decider, prompt
v13) is sent, word for word (`spo_legal/evaluation/jev/prompt_templates/`), so you,
Claude and the judge follow the same rules. `element` is the section you see; `candidate_sentences` are one
version's sentences. Label each version (A-D) on its own.

## Questions and labels (as the judge gets them)

- **Completeness**, each passage. If every sentence in the version were true, would everything the unit states follow, about the same participants and as exactly and as certainly as it states it? A name used for a role word is that participant. Extra claims there do not matter.
  - **pass:** Everything the target passage states follows from the candidate sentences. Wording, order, splitting, connectives and names for role words do not count.
  - **partial:** Some of it follows, but at least one detail, link, qualifier or condition is missing, changed, or stated less exactly or less certainly.
  - **fail:** Nothing it states follows. Shared names or topics alone do not count.
- **Support**, each sentence. If every passage in the source passages were true, would everything the unit states follow, about the same participants and no more exactly, certainly or widely than they state it? A name used for a role word in them (`terdakwa`, `saksi korban`) is that participant. A left-out detail does not matter unless it changes the claim.
  - **pass:** Everything the target sentence states follows from the source passages. A name used for a role word in them (terdakwa, saksi korban) is that participant.
  - **partial:** Some of it follows, but at least one claim or detail does not follow, is changed, or is stated more exactly, more certainly or more widely than the passages state it.
  - **fail:** Nothing it states follows, or it has no sensible reading. Shared names or topics alone do not count.

# Rules

## What is compared

`element` is one part of an Indonesian court decision's reasoning:
`source_passages` are the original text, and `candidate_sentences` were written
back from a symbolic representation of it. Each question asks about one target
unit: the completeness of a passage or the support of a sentence. Use only the
text in `element`, not legal or world knowledge or guesses about the rest of the
case.

## The test, for every unit

1. Read the unit on its own. State what it claims: who or what it is about, what
   it says of them, with every qualifier and link. Do not use the other side to
   decide what it means.
2. Ask whether it follows.
   - Completeness of a passage: if every candidate sentence were true, would
     everything the passage states follow?
   - Support of a sentence: if every source passage were true, would everything
     the sentence states follow?
3. Label it.
   - pass: all of it follows.
   - partial: some of it follows, some does not.
   - fail: none of it follows, or the unit has no sensible reading.

Partial and fail measure how much of the unit holds, not how serious the error
is. A unit with one reversed detail and the rest correct is partial.

## Left out or changed

- Something left out counts only against the completeness of the passage it came
  from.
- A sentence that leaves out a detail still has support if what it states still
  follows. If leaving something out changes the claim, it no longer follows.
  This covers a dropped qualifier, condition, purpose, alternative or
  attribution.
- A claim stated more exactly, more certainly or more widely than the passage
  states it does not follow: an exact time for `sekitar`, a fact for `dapat`, a
  definition without its limiting clause.

## Meaning (must match)

- who did, said, saw or confirmed something, and to whom
- what each detail is said of: the same participant, object, event or element
- negation
- numbers, amounts, dates, times and places, except a count of one (below)
- certainty and precision: `sekitar`, `sekira`, `kurang lebih`, `ditaksir`,
  `diduga`, `dapat`
- purpose versus a completed act: `untuk menjual` is not `menjual`
- conditions, reasons and consequences: `jika`, `karena`, `sehingga`
- alternatives versus combinations: `A atau B` is not `A dan B`, except in a
  plain list of the kinds something covers
- whose account a claim is. A statement the court only reports (`saksi Rani
  menerangkan bahwa …`) is that witness's account. When the court relies on it
  for its own finding (`didukung keterangan saksi …`, `berdasarkan keterangan
  saksi …, sehingga …`), the finding is the court's.
- who reaches a conclusion (`majelis berpendapat`). Leaving it out is partial for
  completeness. For support it still follows, because the court is the author of
  the decision.
- a named source of a finding: `berdasarkan keterangan saksi Rani`
- what a definition covers, and stated conclusions

## Form (never counts)

- wording, word order, grammar, spelling; one passage split into several
  sentences, or several joined
- repetition, doubled numbers (`1 satu`), openings such as `menimbang bahwa`
- a count of one on a plain noun: `1 satu buah laptop` and `laptop`
- connectives and references back to earlier text: `dengan demikian`,
  `berdasarkan pertimbangan di atas`, `dari fakta fakta hukum tersebut di atas`,
  `berdasarkan uraian tersebut`. A named source is meaning (above).
- a name versus a role word for the same participant. Passages often name people
  by role (`terdakwa`, `saksi korban`), while sentences use their names from
  elsewhere in the decision; that is the same person even if this element never
  spells out the name
- `_unk_` (an unreadable word): keeping it keeps it; do not guess its value
- an awkward or broken sentence with exactly one sensible reading
- labels that only introduce content (`Fakta pengambilan:`, `pelaku`, `objek`)
- where an element belongs: its number, charge or article (`ad 2`, `unsur ketiga
  dakwaan primair`, `Pasal 363`)
- a shortened element name that clearly refers to the same element

## Special units

- Heading line (`ad 2 unsur membawa barang`), or a passage that only announces the
  element considered next (`selanjutnya akan dipertimbangkan unsur …`): complete
  when a sentence names the element or clearly treats it as the one discussed.
  Part of the element's wording lost: partial. Not named at all: fail.
- A passage that only introduces what follows (`… pada pokoknya yaitu`) or is cut
  off before it states anything (`berdasarkan fakta fakta yang`, a bare `ad`) is
  complete: it has nothing of its own to carry.
- A sentence that only names an element, repeats a heading, or says "X adalah X"
  states nothing the passages do not: pass for support when the passages name
  that element or participant.
- A sentence with no sensible reading, such as a name followed by a loose phrase
  with no predicate: fail for support.

## Examples

| Source | Reconstruction | Completeness | Support |
| --- | --- | --- | --- |
| Terdakwa mengambil kamera Rani. | Kamera Rani diambil Dwi. (Dwi is the terdakwa) | pass | pass |
| Rama mengambil kamera dan tas pada malam hari. | Rama mengambil kamera. | partial: tas and time missing | pass |
| Terdakwa mengambil 1 satu buah laptop dan 4 empat tas. | Rama mengambil laptop dan tas. | partial: the count of tas missing | pass |
| Saksi Rani menerangkan Rama hadir. | Rama hadir. | partial | partial: a report became a fact |
| Berdasarkan keterangan saksi Rani, Rama hadir. | Rama hadir. | partial: named source missing | pass |
| Didukung keterangan saksi yang menerangkan terdakwa adalah subyek hukum, sehingga tidak terjadi error in persona. | Terdakwa adalah subyek hukum. Tidak terjadi error in persona. | partial: the support and the link missing | pass: the court relies on it |
| Berdasarkan pertimbangan tersebut diatas maka unsur mengambil barang milik orang lain telah terpenuhi. | Unsur mengambil barang telah terpenuhi. | pass | pass |
| Rama tiba sekitar pukul 14.00. | Rama tiba pukul 14.00. | partial | partial |
| Kerugian ditaksir kurang lebih Rp 5.000.000. | Kerugian Rp 5.000.000. | partial | partial |
| Rama membawa kamera untuk dijual. | Rama menjual kamera. | partial | partial |
| Rama mengambil kamera tanpa ijin Rani. | Rama mengambil kamera dengan ijin Rani. | partial | partial |
| Unsur terpenuhi jika ia merusak atau memanjat. | Unsur terpenuhi karena ia merusak dan memanjat. | partial | partial |
| Kendaraan meliputi mobil atau motor. | Kendaraan meliputi mobil dan motor. | pass | pass |
| Mengambil adalah memindahkan barang yang seluruhnya atau sebagian milik orang lain. | Mengambil adalah memindahkan barang milik orang lain. | partial | partial: the definition is narrower |
| Barangsiapa adalah setiap orang yang melakukan tindak pidana. | Barangsiapa adalah setiap orang. | partial | partial: the definition is wider |
| Rama dan Budi mengambil kamera. Budi belum tertangkap. | Rama mengambil kamera dan belum tertangkap. | partial | partial |
| Unsur ini berarti setiap subjek hukum. | Pasal 10 berarti setiap subjek hukum. | partial | partial |
| Rama membawa motor. | Rama membawa motor matic. | pass | partial: `matic` not stated |
| Rama hadir berdasarkan keterangan saksi. | Rama berdasarkan keterangan saksi. | partial | fail: no sensible reading |
| Rama mengambil kamera tanpa ijin Rani. | Rama ambil kamera tak ada ijin Rani. | pass | pass: one reading |
| Rama mengambil kamera tanpa ijin Rani. | Rama tidak ijin kamera Rani. | partial | partial: the link has to be guessed |
| ad 2 unsur membawa barang | Unsur membawa barang terpenuhi. | pass | pass |
| Selanjutnya akan dipertimbangkan unsur ketiga yakni unsur kekerasan. | Unsur ketiga, unsur kekerasan. | pass | pass |
| ad 1 unsur barangsiapa | Unsur barangsiapa adalah unsur. | pass | pass: nothing unsupported |
| Rama mengambil kamera. | Rama pulang. | fail | fail |

# How to label (label.html)

1. Open `label.html`. For each section, label every passage of every version
   (Completeness tab: the label column is left of each passage, for the version
   picked above), then every sentence of every version (Support tab: the label
   column is right of each sentence).
2. When a section is done, you may press **Show Claude's labels**: Claude's label
   and reason appear next to yours and differences are marked. Change yours
   freely. Your labels at the moment you first pressed it are kept in the file as
   your blind labels; the agreement uses those.
3. **Clear** removes your labels for the side and version you are looking at.
   **Start over** removes every label in this browser.
4. Labels are kept in the browser. Press **Save labels.json** at the end of each
   session and put the file in `labels/labels.json`; **Load…** restores it.
