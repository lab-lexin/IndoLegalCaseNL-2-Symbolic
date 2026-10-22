# Bale Bandung 891/Pid.B/2017: source-to-SR review

Reviewer: Codex-assisted source review, 22 October 2026. This is qualitative development
review, not independent gold annotation or legal-correctness assessment. No semantic
score is assigned. No reconstruction was requested.

Read [source packet](01_inputs/packet.json), [initial SR](02_translation/representation.json),
[initial checks](02_translation/validation.json), and [final SR](05_final/representation.json).
The [batch review](../../review.md) supplies settings, usage, and cross-case findings.

## Execution

Two sections, 33 statements. First response is structurally valid; there was no correction.

## Source observations

| Source | SR records | Finding |
| --- | --- | --- |
| p113, p115a-p115b | Both sections | Combined taking/ownership and the separate unlawful-intention discussion retain the correct boundary. |
| p114, p116 | s1-s10, s17-s28 | One taking referent is reused across sections; both amounts, containers, people, relationship, and lack of permission are largely retained. |
| p114 versus p116 | o_tempat_kejadian; s10, s26 | Source p114 says desa ciranjang; p116 says desa cihanjuang. The SR uses the first location description for both, silently losing the variation. |
| p115a, p116 | s15-s16, s33 | Attribution/grounds describe o_unsur_2 and o_unsur_3 instead of the fulfilment claims s14 and s32. |

## Interpretation

This case passed without repair, so its address loss and claim-reference mistakes are
initial translation errors. The successful reuse of one taking event does not by
itself establish faithful reuse of every associated detail.

Raw responses and representations were not changed. Correction files, when present,
remain under `03_corrections/01/`. Proposed fixes require a separate development change.
