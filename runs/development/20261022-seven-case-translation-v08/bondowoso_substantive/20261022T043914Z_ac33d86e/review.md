# Bondowoso 170/Pid.B/2012: source-to-SR review

Reviewer: Codex-assisted source review, 22 October 2026. This is qualitative development
review, not independent gold annotation or legal-correctness assessment. No semantic
score is assigned. No reconstruction was requested.

Read [source packet](01_inputs/packet.json), [initial SR](02_translation/representation.json),
[initial checks](02_translation/validation.json), and [final SR](05_final/representation.json).
The [batch review](../../review.md) supplies settings, usage, and cross-case findings.

## Execution

Two sections, 76 statements. Initial response: 28 reference errors. One repair replaced all 28 affected targets with null; the final SR is structurally valid.

## Source observations

| Source | SR records | Finding |
| --- | --- | --- |
| p215-p216 | s4-s7 | The initial definition structure conflates the taking-completion condition with goods not yet in the taker's control. Repair then erases the explicit displacement requirement and goods-definition targets. |
| p218-p221 | s13, s18, s20, s22, s29 | Repair removes date/time, climbing/dropping manner, homeward destination, sale/medicine purpose, and six-green/two-red composition. |
| p220 | s21-s25 | Instruction and arrest references survive, but the explicit lack of opportunity to sell before arrest is not represented even in the initial SR. |
| p225, p230-p240 | s36, s51-s75 | Null replacements remove price, testimony content, credibility assessment, ownership reasoning, family relationship, and legal classification content. |
| p222, p242 | o_element_2_fulfilment, o_element_3_fulfilment; s27, s76 | Fulfilled/unfulfilled claims reside in object labels, with attribution attached to those objects instead of explicit conclusion statements. |
| p243 | No corresponding statement | The court's explicit decision not to examine the next element is omitted. |

## Interpretation

Initial s22: `[o_taking_event, maksud_pengambilan, untuk_dijual_dan_membeli_obat_neneknya]`.
Final s22: `[o_taking_event, maksud_pengambilan, null]`.

The initial target retained some source content but violated the reference contract.
The repair satisfied that contract by deleting the content. Neither is a faithful final encoding.

Raw responses and representations were not changed. Correction files, when present,
remain under `03_corrections/01/`. Proposed fixes require a separate development change.
