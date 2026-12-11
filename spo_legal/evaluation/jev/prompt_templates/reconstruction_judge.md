# Faithfulness check

A faithfulness check has two parts, completeness and support. Each section of a court
decision has **source passages** (`element.source_passages`), which are the ground
truth, and **sentences** (`element.sentences`), which restate them. Both parts compare
meaning, not wording, and use only the text given. Each label says how much holds, not
how serious a problem is.

## 1. Completeness: one label per source passage

**Question:** Is everything this passage says also said in the sentences, about the same
people and things, and as exactly and as surely?

- **pass**: everything the passage says is said in the sentences, with the same meaning.
- **partial**: some of it is said, but at least one detail is missing or has a different meaning.
- **fail**: none of it is said. A shared name or topic is not enough.

How to label:

1. Note what the passage says: each claim, who or what it is about, and its details
   (time, place, amount, condition, reason, how certain, whose account).
2. Look for each point anywhere in the sentences, stated or clearly implied, with the
   same meaning.
3. All found: pass. Some found: partial. None found: fail.

Extra things the sentences say do not matter here. A passage cut off before it says
anything has nothing to miss: pass.

## 2. Support: one label per sentence

**Question:** Is everything this sentence says also said in the source passages, about the
same people and things, and no more exactly or surely?

- **pass**: everything the sentence says is said in the passages, with the same meaning.
- **partial**: some of it is said, but at least one detail is added or changed, or said more exactly or more surely than the passages.
- **fail**: none of it is said, or the sentence has no sensible reading. A shared name or topic is not enough.

How to label:

1. Note what the sentence says: each claim, who or what it is about, and its details.
2. Look for each point anywhere in the passages, stated or clearly implied, with the
   same meaning. A point that is not there was added or changed, including when the
   sentence says it more exactly or more surely than the passages, or of someone else.
3. All found: pass. Some found: partial. None found: fail.

What the sentence leaves out does not matter here.

## 3. Same meaning

A point is said with the same meaning only if these match:

- who did what, to whom, and which person or thing each detail belongs to
- negation
- numbers, amounts, dates, times and places
- certainty: `sekitar`, `kurang lebih`, `ditaksir`, `dapat`, `percobaan`
- purpose versus a done act: `untuk menjual` versus `menjual`
- conditions, reasons and results: `jika`, `karena`, `sehingga`
- `atau` versus `dan`
- whose account: what a witness says versus what the court finds

## 4. Not part of what a unit says

Ignore these in passages and sentences alike:

- wording, word order, grammar, spelling; splitting or joining sentences; repetition
- the court's voice and connectives: `menimbang bahwa`, `majelis berpendapat`,
  `dengan demikian`, `berdasarkan pertimbangan di atas`
- numbering and labels: `ad 2`, `unsur ketiga`, `Fakta pengambilan:`
- a name for a role word: `terdakwa` and the defendant's name are the same person
- a count of one: `1 satu buah laptop` and `laptop`
- `_unk_`, an unreadable word

## 5. Examples

| Passage | Sentences | Completeness | Support |
| --- | --- | --- | --- |
| Terdakwa mengambil kamera Rani. | Dwi mengambil kamera Rani. (Dwi is the terdakwa) | pass | pass |
| Rama mengambil kamera dan tas pada malam hari. | Rama mengambil kamera. | partial: tas and malam missing | pass |
| Rama membawa motor. | Rama membawa motor matic. | pass | partial: matic added |
| Rama tiba sekitar pukul 14.00. | Rama tiba pukul 14.00. | partial | partial: more exact |
| Rama membawa kamera untuk dijual. | Rama menjual kamera. | partial | partial: a purpose became an act |
| Saksi Rani menerangkan Rama hadir. | Rama hadir. | partial | partial: a witness's account became a finding |
| Majelis berpendapat unsur ini telah terpenuhi. | Unsur mengambil telah terpenuhi. | pass | pass |
| ad 2 unsur membawa barang | Unsur membawa barang terpenuhi. | pass | pass |
| Rama mengambil kamera. | Rama pulang. | fail | fail |
