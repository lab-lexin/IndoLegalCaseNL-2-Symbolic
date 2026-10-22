# Sukoharjo 156/Pid.B/2016: source-to-SR review

Reviewer: Codex-assisted source review, 22 October 2026. This is qualitative development
review, not independent gold annotation or legal-correctness assessment. No semantic
score is assigned. No reconstruction was requested.

Read [source packet](01_inputs/packet.json), [initial SR](02_translation/representation.json),
[initial checks](02_translation/validation.json), and [final SR](05_final/representation.json).
The [batch review](../../review.md) supplies settings, usage, and cross-case findings.

## Execution

Three sections, 39 statements. Initial response: two reference errors. One repair substitutes existing object IDs, producing two self-relations.

## Source observations

| Source | SR records | Finding |
| --- | --- | --- |
| p125 | s6 | Repair changes the target pengemudi taksi into o_andi: Andi's role becomes Andi, erasing the driver role. |
| p124-p125 | s21 | Repair attributes o_saksi_saksi, labeled witness testimony, to itself rather than preserving who provided it. |
| p125 | s7 | Initial generation describes the object labeled mesin mobil menyala using terbuka. This is not the engine-running statement in the source. |
| p125 | s9 | Initial generation asserts that Andi performed the eating action, although the source states eating as his purpose for leaving. |
| p125 | s10 | An event's timing points to an action statement s8 as though it were an event referent. |
| p125, p133 | s14-s20 | Handover remains purpose-qualified; the same joint sale connects Didik, Hengki, taxi, buyer, and price. |
| p126, p129, p135 | o_element_2_conclusion, o_element_3_conclusion, o_element_4_conclusion; s23-s27, s38-s39 | Complete conclusions are stored as object labels instead of independently expressed claims. |

## Interpretation

Initial s6: `[o_andi, peran_sebagai, pengemudi taksi]`.
Final s6: `[o_andi, peran_sebagai, o_andi]`.
This is an object self-relation, not a structural dependency cycle. It is valid under
the structural contract but does not preserve the driver's role.

Raw responses and representations were not changed. Correction files, when present,
remain under `03_corrections/01/`. Proposed fixes require a separate development change.
