# Labelling guidelines

Everything under "Rules" is the text Jev v12 is sent, word for word
(`spo_legal/evaluation/jev/prompt_templates/`), so you, Claude and Jev follow the
same rules. `element` is the section you see; `candidate_sentences` are one
version's sentences. Label each version (A-D) on its own.

## Questions and labels (as Jev gets them)

- **Completeness**, each passage: if every sentence of the version were true, would
  everything the passage states follow? Extra claims there do not matter.
  - **pass:** Everything the target passage states follows from the candidate sentences. Wording, order and splitting do not count.
  - **partial:** Some of it follows, but at least one detail, link, qualifier or condition is missing or changed.
  - **fail:** Nothing it states follows. Shared names or topics alone do not count.
- **Support**, each sentence: if every source passage were true, would everything the
  sentence states follow? A left-out detail does not matter unless it changes the claim.
  - **pass:** Everything the target sentence states follows from the source passages.
  - **partial:** Some of it follows, but at least one claim or detail does not follow or is changed.
  - **fail:** Nothing it states follows, or it states no claim. Shared names or topics alone do not count.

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
   - fail: none of it follows, or the unit states no claim.

Partial and fail measure how much of the unit holds, not how serious the error
is. A unit with one reversed detail and the rest correct is partial.

## Left out or changed

- Something left out counts only against the completeness of the passage it came
  from.
- A sentence that leaves out a detail still has support if what it states still
  follows. If leaving something out changes the claim, it no longer follows.
  This covers a dropped qualifier, condition, purpose, alternative or
  attribution.

## Meaning (must match)

- who did, said, saw or confirmed something, and to whom
- what each detail is said of: the same participant, object, event or element
- negation
- numbers, amounts, dates, times and places
- certainty and precision: `sekitar`, `kurang lebih`, `diduga`, `dapat`
- purpose versus a completed act: `untuk menjual` is not `menjual`
- conditions, reasons and consequences: `jika`, `karena`, `sehingga`
- alternatives versus combinations: `A atau B` is not `A dan B`, except in a
  plain list of the kinds something covers
- whose account a claim is: a witness's statement is not a fact the court found
- who reaches a conclusion (`majelis berpendapat`). Leaving it out is partial for
  completeness. For support it still follows, because the court is the author of
  the decision.
- a named source of a finding: `berdasarkan keterangan saksi Rani`
- what a definition covers, and stated conclusions

## Form (never counts)

- wording, word order, grammar, spelling; one passage split into several
  sentences, or several joined
- repetition, doubled numbers (`1 satu`), openings such as `menimbang bahwa`
- bare connectives: `dengan demikian`, `berdasarkan pertimbangan di atas`
- a name versus a role word for the same participant. Passages often name people
  by role (`terdakwa`, `saksi korban`), while sentences use their names from
  elsewhere in the decision; that is the same person even if this element never
  spells out the name
- `_unk_` (an unreadable word): keeping it keeps it; do not guess its value
- an awkward or broken sentence with exactly one sensible reading
- labels that only introduce content (`Fakta pengambilan:`), and an article named
  only to say where the element belongs
- a shortened element name that clearly refers to the same element. For support
  this is form; the passage that states the full wording is still partial for
  completeness.

## Special units

- Heading line (`ad 2 unsur membawa barang`): complete when a sentence names the
  element or clearly treats it as the one discussed. The number is form. Part of
  the wording lost: partial. Not named at all: fail.
- No claim: a sentence such as a name followed by a loose phrase, or "X adalah X",
  has fail for support.

## Examples

| Source | Reconstruction | Completeness | Support |
| --- | --- | --- | --- |
| Terdakwa mengambil kamera Rani. | Kamera Rani diambil Dwi. (Dwi is the terdakwa) | pass | pass |
| Rama mengambil kamera dan tas pada malam hari. | Rama mengambil kamera. | partial: tas and time missing | pass |
| Saksi Rani menerangkan Rama hadir. | Rama hadir. | partial | partial: a report became a fact |
| Berdasarkan keterangan saksi Rani, Rama hadir. | Rama hadir. | partial: named source missing | pass |
| Dengan demikian unsur terpenuhi. | Unsur terpenuhi. | pass | pass |
| Rama tiba sekitar pukul 14.00. | Rama tiba pukul 14.00. | partial | partial |
| Rama membawa kamera untuk dijual. | Rama menjual kamera. | partial | partial |
| Rama mengambil kamera tanpa ijin Rani. | Rama mengambil kamera dengan ijin Rani. | partial | partial |
| Unsur terpenuhi jika ia merusak atau memanjat. | Unsur terpenuhi karena ia merusak dan memanjat. | partial | partial |
| Kendaraan meliputi mobil atau motor. | Kendaraan meliputi mobil dan motor. | pass | pass |
| Mengambil adalah memindahkan barang yang seluruhnya atau sebagian milik orang lain. | Mengambil adalah memindahkan barang milik orang lain. | partial | partial: the definition is narrower |
| Rama dan Budi mengambil kamera. Budi belum tertangkap. | Rama mengambil kamera dan belum tertangkap. | partial | partial |
| Unsur ini berarti setiap subjek hukum. | Pasal 10 berarti setiap subjek hukum. | partial | partial |
| Rama membawa motor. | Rama membawa motor matic. | pass | partial: `matic` not stated |
| Rama hadir berdasarkan keterangan saksi. | Rama berdasarkan keterangan saksi. | partial | fail: no claim |
| Rama mengambil kamera tanpa ijin Rani. | Rama ambil kamera tak ada ijin Rani. | pass | pass: one reading |
| Rama mengambil kamera tanpa ijin Rani. | Rama tidak ijin kamera Rani. | partial | partial: the link has to be guessed |
| ad 2 unsur membawa barang | Unsur membawa barang terpenuhi. | pass | pass |
| Rama mengambil kamera. | Rama pulang. | fail | fail |

## Chips are optional

You may skip them.

Tick what the problem is about. They feed the "what partial means" count.

| Chip | Use when |
|---|---|
| detail | an object, description or circumstance is missing or changed |
| basis | the ground is dropped or changed (`berdasarkan keterangan saksi …`, `dari uraian di atas`) |
| attribution | who states or concludes is dropped or changed (`majelis berpendapat`, `menurut saksi`) |
| role | an act or role is given to a different participant |
| quantity | a number, amount, date, time or place is missing or changed |
| negation | a negation is lost or added |
| scope | an alternative, condition, `seluruhnya atau sebagian`, or reach of a claim changed |
| intent | a purpose became an act, or an intent word was lost (`dengan maksud`) |
| added | (support) the sentence claims something the source does not state |
| other | anything else; add a short note |

## Order of work

1. Label every passage for every version (completeness), then every sentence of
   every version (support). The page will not let you commit until all are labelled.
2. Commit. Your labels are locked as your **blind** labels.
3. Claude's labels and reasons appear. Keep yours or take Claude's; this becomes
   your **final** label. Both are saved.
