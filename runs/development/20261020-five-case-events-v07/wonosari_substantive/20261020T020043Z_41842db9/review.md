# Wonosari failed-attempt review

Date: 2026-10-20. Reviewer: Codex-assisted inspection; no independent semantic score.
See the [batch review](../../review.md) for settings and cross-case findings.

This case failed after its first reference correction. There is no accepted core,
no `05_final`, and no verbalization. Read [the source](01_inputs/packet.json),
[initial attempt](02_translation/representation.json), and
[corrected attempt](03_corrections/01/representation.json).

## Exact failure

The initial output had five undeclared prose targets in `s1`–`s5`. Correction added
five object entries and resolved those references, but also changed an unaffected
record:

```text
Initial s22:   [s21, dinyatakan_oleh, o_court]
Corrected s22: [s22, dinyatakan_oleh, o_court]
```

The corrected statement refers to itself, producing
`cyclic_statement_or_group_reference`. This is a new correction error. The model
response arrived successfully; validation rejected its contents. Cycles are outside
the current reference-only retry policy, so a second correction was not attempted.
The preservation check did not run because structural rejection came first;
`preservation_valid: null` is not a pass.

## Content observations on unaccepted attempts

| Observation | Source | SPO evidence and effect |
| --- | --- | --- |
| Taking event connects the actor, phone, house, and time. | `p219` | `s6`–`s10`; these are useful event links, but the attempt remains unaccepted. |
| Sold item is now explicit. | `p225` | `s25`–`s27` connect defendant, sale, phone, and Rp1,200,000. The earlier development run lacked the sale-item link. Buyer remains only in the sale label rather than a buyer relation. |
| Proof qualification is retained. | `p220` | `s13` includes “secara sah dan meyakinkan menurut hukum.” |
| Definition content remains in labels and uses a questionable causal subject. | `p217`–`p218` | Added definition objects contain full propositions; `s3` makes the statement that a source explains something (`s2`) the cause of goods leaving owner control, instead of representing the described control change as the cause. |
| Full ownership qualifier is lost. | `p223`: the phone is entirely Medi Widodo's. | `s16` says `milik`, without retaining `seluruhnya`. |
| Evidence relations are incomplete. | `p219`, `p222`, `p225` | Some grounds use testimony objects, but `s12`, `s19`, and `s29` use the defendant person directly where the source concerns the defendant's account. Compatibility between accounts is not explicit. |
| Scope and sequence are incomplete. | `p225`–`p226` | `s24` attaches no-permission to the defendant without the taking event. Taking-before-sale is not explicitly linked. |

No reconstruction can be assessed for this case. No attempt was manually patched
or substituted to turn this failed execution into a successful one.
