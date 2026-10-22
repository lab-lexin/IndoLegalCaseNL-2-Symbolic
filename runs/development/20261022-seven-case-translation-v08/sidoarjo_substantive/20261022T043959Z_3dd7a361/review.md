# Sidoarjo 13/Pid.S/2017: source-to-SR review

Reviewer: Codex-assisted source review, 22 October 2026. This is qualitative development
review, not independent gold annotation or legal-correctness assessment. No semantic
score is assigned. No reconstruction was requested.

Read [source packet](01_inputs/packet.json), [initial SR](02_translation/representation.json),
[initial checks](02_translation/validation.json), and [final SR](05_final/representation.json).
The [batch review](../../review.md) supplies settings, usage, and cross-case findings.

## Execution

One combined section, 18 statements. Initial response: one reference error. One repair replaces sepi with null.

## Source observations

| Source | SR records | Finding |
| --- | --- | --- |
| p238-p241 | Section and s16-s18 | Combined-element organization and claim-level conclusion attribution/grounds survive. |
| p240 | s4-s5 | Open and unlocked states are retained as unary predicates with null. These nulls are meaningful. |
| p240 | s6 | Initial quiet-surroundings content is attached to the donation box; repair then erases sepi entirely. |
| p240 | s2-s3 | The terrace detail and after-Friday-prayers timing are omitted; time is attached to the box rather than an occurrence. |
| p240 | s12-s14 | Source says the shirt is searched. The SR makes the shirt pocket the search target, which is more specific than the stated action. |

## Interpretation

Initial s6: `[o_donation_box, suasana, sepi]`.
Final s6: `[o_donation_box, suasana, null]`.
The attachment is already questionable before repair; afterward the explicit quiet
condition is absent. A blanket ban on null would also reject the legitimate s4-s5 states.

Raw responses and representations were not changed. Correction files, when present,
remain under `03_corrections/01/`. Proposed fixes require a separate development change.
