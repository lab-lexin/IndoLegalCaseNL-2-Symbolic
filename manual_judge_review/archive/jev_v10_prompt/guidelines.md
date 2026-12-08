# Labelling guidelines

These are the judge's rules (Jev prompt v10, `spo_legal/evaluation/jev/prompt_templates/`)
in plain words. You apply the same rules, so any disagreement is about the text,
not about different instructions.

## What you see

One **section** is one part of a decision's reasoning (an element discussion or a
block of shared reasoning). You see:

- the **source passages**: every passage the translator got, in order, including a
  first line that only names the element (`ad 1 unsur barang siapa`). Label every
  one the same way: it was passed to the translator, so its meaning should come back;
- four **versions** (A, B, C, D) of the **reconstructed sentences**, each written
  back from a different translation of the same section. You are not told which
  configuration made which version.

Use only the text of this section, not legal knowledge or the rest of the case.

## The two questions

**Completeness** (one label per passage per version): is every meaning the passage
states still present, unchanged, somewhere in that version's sentences? Look across
all sentences: a passage is often split or reordered. Extra claims in the sentences
do not matter here.

**Support** (one label per sentence): is every claim the sentence makes stated, with
the same meaning, in the source passages? Several passages can
support one sentence together. Details the sentence leaves out do not matter here,
unless leaving them out turns it into a different claim (`untuk menjual` →
`menjual`, a condition dropped).

Something left out counts only against completeness. Something added or changed
counts only against support.

## Labels

| Label | Completeness (passage) | Support (sentence) |
|---|---|---|
| **pass** | No meaning is missing or changed. Wording, order and splitting do not count. | Every claim is stated in the source. Details it leaves out do not count. |
| **partial** | Some meaning is present, but at least one stated detail, link or condition is missing or changed. | Some claims are supported, but at least one claim or detail is not stated or is stated differently. |
| **fail** | Nothing the passage states is present. Shared names or topics alone do not count. | Nothing the sentence claims is stated. Shared names or topics alone do not count. |

There are only these three labels. Pass means **no meaning change at all**.
Anything less, however small, is partial. When unsure between two labels, pick the
one the text supports best; there is no "uncertain".

## Form is not meaning (never makes a unit partial)

- different wording, order, grammar, spelling or awkward phrasing with the same meaning
- one passage split into several sentences, or several passages joined
- repetition, doubled numbers (`1 satu`), openings such as `menimbang bahwa`
- `_unk_` (an unreadable word): keeping it keeps it; do not guess its value
- a name for a role word of the same person (`terdakwa` → `Dwi handika`), even if
  this section never spells out the name

## Meaning (must match)

- who did, said, saw or confirmed something, and to whom (a role given to a
  different person is a defect)
- negation
- numbers, quantities, amounts, dates, times and places
- which object or person a detail belongs to
- purpose versus a completed act (`untuk menjual` is not `menjual`)
- alternatives versus combinations (`A atau B` is not `A dan B`)
- conditions, reasons, consequences (`jika`, `karena`, `sehingga`)
- definitions and stated conclusions

The judge's rules do not name two common cases, but they follow from "who said" and
"reasons" above, so apply them the same way every time: dropping who concludes
(`majelis berpendapat`) or the stated basis (`berdasarkan keterangan saksi …`,
`dari uraian di atas`) is a missing meaning, so partial.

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
