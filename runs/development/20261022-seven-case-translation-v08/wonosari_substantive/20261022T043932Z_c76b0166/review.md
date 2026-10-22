# Wonosari 1/Pid.B/2017: source-to-SR review

Reviewer: Codex-assisted source review, 22 October 2026. This is qualitative development
review, not independent gold annotation or legal-correctness assessment. No semantic
score is assigned. No reconstruction was requested.

Read [source packet](01_inputs/packet.json), [initial SR](02_translation/representation.json),
[initial checks](02_translation/validation.json), and [final SR](05_final/representation.json).
The [batch review](../../review.md) supplies settings, usage, and cross-case findings.

## Execution

Three sections, 49 statements. Initial response: 12 reference errors. One repair replaced 11 targets with null and changed one statement's subject to an existing object.

## Source observations

| Source | SR records | Finding |
| --- | --- | --- |
| p217-p218 | s2-s4 | Initial raw-string definition contents become null, erasing the explanations of taking and goods. |
| p219 | s7-s12 | Taking, phone, time, origin, and address remain connected. |
| p219 | s5-s6, s16-s17 | Testimony/finding targets are erased. Repair changes undeclared claim reference s_fakta_terungkap in s17 into o_fakta_pengambilan rather than creating an explicit claim. |
| p220, p223, p226 | s21-s22, s32-s33, s48-s49 | Conclusion attribution/grounds attach to element objects rather than their conclusion statements s20, s31, and s47. |
| p222-p223 | o_handphone, o_barang_bukti | The same physical phone is represented with separate item/evidence IDs without an identity link. |
| p225-p226 | s38-s40, s44 | Sale item and price survive, but repair erases the explicit melawan_hukum target of s44. |

## Interpretation

Initial s2 ends in the raw text `memindahkan sesuatu dari tempat semula ke tempat lain`.
Final s2 is `[o_pengambilan_def, arti_mengambil_ialah, null]`.
The phrase needed representation; replacing it with null loses the definition.

Raw responses and representations were not changed. Correction files, when present,
remain under `03_corrections/01/`. Proposed fixes require a separate development change.
