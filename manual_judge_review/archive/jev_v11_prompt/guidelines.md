# Labelling guidelines

Everything under "Rules" is copied word for word from what Jev v11 is sent
(`reconstruction_judge.md`, `criteria.json`), so you, Claude and Jev follow the same
text. `element` means the section you see; "candidate sentences" are one version's
sentences. Label each of the versions A-D on its own.

## Questions and labels

- **Completeness** (each passage): is every meaning of the passage still present,
  unchanged, in that version's sentences? Extra claims there do not matter.
- **Support** (each sentence): is every claim of the sentence stated, with the same
  meaning, in the source passages? Details it leaves out do not matter.

| Label | Completeness (passage) | Support (sentence) |
|---|---|---|
| **pass** | No meaning of the target passage is missing or changed in the candidate sentences. Wording, order and splitting do not count. | Every claim in the target sentence is stated in the source passages. Details it leaves out do not count against it. |
| **partial** | Some meaning of the target passage is present, but at least one stated detail, link or condition is missing or changed. | Some claims are supported, but at least one claim or detail is not stated in the source passages or is stated differently. |
| **fail** | Nothing the target passage states is present. Shared names or topics alone do not count. | Nothing the target sentence claims is stated. Shared names or topics alone do not count. |

# Rules

`element` is one part of an Indonesian court decision's reasoning:
`source_passages` are the original text, and `candidate_sentences` were written
back from a symbolic representation of it. Each question asks about one target
unit: completeness for a passage (is every meaning it states still present in
the sentences?) or support for a sentence (is every claim it makes stated in the
passages?).

These are separate. Something left out is a completeness problem of the passage
it came from, never a support problem of a sentence. An added or changed claim
is a support problem of that sentence; it does not reduce completeness while the
source meaning is still present.

## Completeness of a passage

1. Read the whole passage. Note each thing it states: who did, said, saw or
   confirmed what, the objects, amounts, times and places, and every condition,
   purpose, reason, alternative or conclusion it attaches.
2. Look for each meaning across all candidate sentences, not only the most
   similar one. One passage is often spread over several sentences, in a
   different order.
3. pass: every meaning is present and unchanged. partial: at least one meaning
   is missing or changed, but some substance is present. fail: none is present.

## Support of a sentence

1. Read the whole sentence. Note each claim, including what it says about the
   participants and circumstances and how events or claims are linked.
2. Look for each claim across all source passages. Several passages can
   jointly support one sentence. Check that the source states the same
   relationship, with the same scope, attached to the same thing.
3. A detail the sentence leaves out is not a support problem. But if leaving it
   out turns the claim into a different claim, such as a condition dropped from
   a conditional statement or `untuk menjual` becoming `menjual`, that new
   claim is unsupported.
4. pass: every claim is supported. partial: at least one claim or detail is not
   stated or is stated differently, but some substance is supported. fail:
   nothing is supported.

## Claims, not words

- Compare claims: who or what a unit is about, and what it says of it. The same
  words attached to something else are a changed claim, even if every word occurs.
- An awkward or ungrammatical sentence whose claim is still clear is only a form
  difference. A sentence that states no claim, such as a name followed by a loose
  phrase, has no support: fail.
- Partial when something true of the other side remains. Fail when nothing does.
- An article (`Pasal 10`) named only to say where the element belongs is not an
  added claim. An article put in place of what the source speaks about is a
  changed claim.
- A heading line (`ad 2 unsur membawa barang`) says which element is discussed. It
  is complete when a sentence names that element with the same wording or treats
  it as the one discussed. Its number is form. Part of its wording lost or changed
  is partial.
- A named source of a fact or conclusion (`berdasarkan keterangan saksi Rani`) is
  meaning. A bare connective (`dengan demikian`, `berdasarkan pertimbangan di
  atas`) is form.

## Evidence

Use only the text in `element`, not legal or world knowledge or guesses about
the rest of the case. A plausible detail that is not written there is
unsupported. Shared names or topics alone are not a match.

## Names and role words

Passages often refer to people only by role (`terdakwa`, `saksi korban`,
`saksi`, `pemilik`), while the reconstruction uses their names from elsewhere in
the decision. A name and the role word for the same participant are the same
person, even when this element never spells out the name. It is a defect only
when an action or role is given to a different participant, such as the
witnesses confirming something becoming the defendant confirming it.

## Form is not meaning

These never make a unit partial:

- different wording, order, grammar, spelling or awkward phrasing with the same meaning
- one passage split into several sentences, or several passages joined into one
- repetition, doubled number forms such as `1 satu` and `1`, and openings such as `menimbang bahwa`
- `_unk_`, which marks an unreadable word: keeping it keeps it; do not guess its value

These are meaning and must match:

- who did, said, saw or confirmed something, and to whom
- negation
- numbers, quantities, amounts, dates, times and places
- which object or person a detail belongs to
- purpose or intention versus a completed action (`untuk menjual` is not `menjual`)
- alternatives versus combinations (`A atau B` is not `A dan B`), except in a plain
  list of the kinds something covers, where `dan` and `atau` mean the same
- conditions, reasons and consequences (`jika`, `karena`, `sehingga`)
- definitions and stated conclusions

## Examples

| Source passage | Reconstructed sentence | Completeness of the passage | Support of the sentence |
| --- | --- | --- | --- |
| Terdakwa mengambil kamera lalu menjualnya kepada Rani. | Terdakwa mengambil kamera. | partial: the sale is missing | pass: leaving out the sale is not a support problem |
| Terdakwa mengambil kamera. | Terdakwa mengambil kamera lalu menjualnya kepada Rani. | pass: the added sale does not matter here | partial: the sale is not stated |
| Rama membawa kamera untuk diserahkan kepada Rani. | Rama menyerahkan kamera kepada Rani. | partial: the purpose became a completed handover | partial: the completed handover is not stated |
| Terdakwa memakai salah satu kunci yang dibawanya. | Terdakwa memakai kedua kunci yang dibawanya. | partial: one key became both keys | partial: both keys is not stated |
| Unsur ini terpenuhi jika ia mencuri atau merusak. | Unsur ini terpenuhi karena ia mencuri dan merusak. | partial: the condition and the alternative changed | partial: the reason and the combination are not stated |
| Terdakwa membawa sepeda motor. | Terdakwa membawa sepeda motor matic. | pass | partial: `matic` is not stated in this element |
| Saksi membenarkan identitas terdakwa. | Terdakwa membenarkan identitasnya. | partial: the confirmer changed | partial: the confirmer is not stated |
| Terdakwa menjual motor milik saksi korban. | Dwi handika menjual motor milik Muslikhudin. | pass: names for the same participants | pass |
| Unsur ini adalah perbuatan membawa barang. | Pasal 10 adalah perbuatan membawa barang. | partial: said of the article, not of the element | partial: not stated of the article |
| Terdakwa hadir berdasarkan keterangan saksi Rani. | Terdakwa berdasarkan keterangan saksi. | partial: his presence and the witness's name are missing | fail: it states no claim |
| Dengan demikian terdakwa bersalah. | Terdakwa bersalah. | pass: a bare connective is form | pass |
| Kendaraan meliputi mobil atau motor. | Kendaraan meliputi mobil dan motor. | pass: a list of kinds | pass |
| ad 2 unsur membawa barang | Unsur membawa barang adalah memindahkan barang. | pass: the element is named | partial: the definition is not stated |


## Chips (optional, for non-pass labels)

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
