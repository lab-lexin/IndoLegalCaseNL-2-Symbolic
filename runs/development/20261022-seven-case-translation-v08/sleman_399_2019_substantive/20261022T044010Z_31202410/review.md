# Sleman 399/Pid.B/2019: source-to-SR review

Reviewer: Codex-assisted source review, 22 October 2026. This is qualitative development
review, not independent gold annotation or legal-correctness assessment. No semantic
score is assigned. No reconstruction was requested.

Read [source packet](01_inputs/packet.json), [initial SR](02_translation/representation.json),
[initial checks](02_translation/validation.json), and [final SR](05_final/representation.json).
The [batch review](../../review.md) supplies settings, usage, and cross-case findings.

## Execution

Three sections, 50 statements. Initial response: 30 reference errors. One repair adds 21 referents and replaces 30 arguments; no target is erased through null.

## Source observations

| Source | SR records | Finding |
| --- | --- | --- |
| p561, p585, p598 | Three sections; s28-s29, s40-s41, s49-s50 | Combined fraud, participation, concurrence, and attributed fulfilment conclusions survive, although some headings are shortened. |
| p573, p595, p603 | s4-s13, s35-s39, s43-s48 | Many names, employment dates, purchase dates, and per-defendant customer counts survive. |
| p563-p569, p586-p590, p599 | s17-s20, s30-s32, s42 | Attributed definitions are reduced to topics or generic tags. Their substantive explanations and qualifications are largely missing. |
| p574-p582 | s21-s27 | Promised bonus/royalty amounts, conditions, duration, payment date, individual prices/payment details, failure to appear, inability to contact, and non-receipt of royalties are largely omitted. |
| p593-p596, p600-p605 | s33-s39, s43-s48 | Repeated transaction and promise details are not fully represented; later date-only purchase statements often omit the purchased item. |
| p576 | s25 | The purchased-product target resolves to the Power Tech company object rather than an item/product referent. |
| p584, p597, p606 | s28-s29, s40-s41, s49-s50 | Conclusions have attribution but no explicit links to their stated grounds. |

## Interpretation

Initial s22 has free target `juicer`; repair declares o_juicer and uses that ID.
This preserves the target while fixing its reference. However, omitted royalty and
payment content was already absent from the initial SR and lies outside reference repair.

The translation returned STOP with 3,376 output tokens, below the 8,192 limit. This was
not truncation. Section recovery and a successful correction demonstrate execution
on a non-theft input, not faithful generalization of its full reasoning.

Raw responses and representations were not changed. Correction files, when present,
remain under `03_corrections/01/`. Proposed fixes require a separate development change.
