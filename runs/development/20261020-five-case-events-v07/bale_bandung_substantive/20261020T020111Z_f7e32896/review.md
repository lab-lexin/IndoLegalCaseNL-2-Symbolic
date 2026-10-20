# Bale Bandung source review

Date: 2026-10-20. Reviewer: Codex-assisted inspection; no independent semantic score.
See the [batch review](../../review.md) for settings and cross-case findings.

The initial output passed structural validation: 15 objects, 31 statements, two
sections, and two groups. No correction was called. Read
[the source](01_inputs/packet.json), [accepted SPO](05_final/representation.json),
and [reconstruction](05_final/reconstruction.txt) together.

| Observation | Source | SPO evidence and effect |
| --- | --- | --- |
| Event circumstances and money/container/owner links are present. | `p114`, `p116` | One taking object connects time, place, and both money items; relations identify the wallet/bag and owners. One event with two items is not inherently an error. |
| Conclusion attribution now uses the claim. | `p115a` | `s14` attributes fulfilled-element statement `s13` to the court; this improves on the earlier element-object attribution. |
| Stated evidential support is represented. | `p114`, `p116` | `s10`–`s12` and `s27`–`s29` link the grouped facts to witness testimony, defendant testimony, and physical evidence. |
| Permission is scoped to the event. | `p116` | `s25`–`s26` connect the taking's lack of knowledge/permission to Roni and Dini. |
| Source place variation is silently resolved. | `p114` says Ciranjang; `p116` says Cihanjuang. | One `o_place` label chooses Cihanjuang and is used for both sections. The earlier section's wording disappears and the reconstruction repeats the chosen version. |
| Actor is only embedded in the event label. | `p114`, `p116` name the defendant as taker. | `o_taking` is labelled “pengambilan uang oleh terdakwa”; there is no separate defendant object/actor edge. Text survives in the label, but the actor is not directly accessible as an SPO participant. |

The same taking object is reused across sections, although several facts are
repeated as new statements. Repetition alone is not a meaning error and does not
justify changing the schema. The combined taking/ownership heading and separate
intent heading preserve the packet's organization.

No saved core or raw response was edited.
