# Sukoharjo source review

Date: 2026-10-20. Reviewer: Codex-assisted inspection; no independent semantic score.
See the [batch review](../../review.md) for settings and cross-case findings.

The pipeline completed after one correction: 28 objects, 40 statements, three
sections, and two groups. Read [the source](01_inputs/packet.json),
[accepted SPO](05_final/representation.json), and
[reconstruction](05_final/reconstruction.txt) together.

| Observation | Source | SPO evidence and effect |
| --- | --- | --- |
| Joint sale now connects both sellers, item, buyer, and price. | `p125`, `p133` | `s15`–`s19` use one sale event for Didik, Hengki, the taxi, a buyer, and Rp22,000,000. This fixes the earlier missing sold-item connection. |
| Carrying/handover still lack their item; purpose becomes completion. | `p125`, `p133`: taxi carried toward Bonoloyo “untuk diserahkan.” | `s12` identifies defendant and destination, without the car. `s13`–`s14` assert handover to Didik/Hengki without the item or intended status. |
| Evidence connection has the wrong relation. | `p124`: accounts linked with physical evidence support the finding. | `s20` says witness testimony was “diperoleh_di” physical evidence. The declared defendant-testimony object is unused. |
| Ownership relation selects an unsupported target/reading. | `p131` appends Arip's name after the company owner in unpunctuated source. | `s30` says Arip is owner of the company. That company-ownership assertion is not established by the passage; the ambiguity should remain visible. |
| Requested object is collapsed into the actual car and loses qualifiers. | `p132`: request for a car without BPKB, Toyota Avanza Veloz 2014. | `s33` uses the actual taxi object as request target, omitting “tanpa BPKB” and “Veloz.” No explicit link retains the phone call before the taking. |
| Same predicate has inconsistent referents. | `p124`, `p131` | `melakukan_pengambilan` targets an event in `s1` but the car directly in `s28`; reuse has not produced a consistent relation meaning. |
| Buying clothes is weakened during correction. | `p134`: proceeds used for needs and buying clothes. | Initial `s37` targets undeclared `membeli_pakaian`; correction changes it to `o_pakaian` labelled only “pakaian,” losing the buying action. Structural preservation passes because `s37` was editable. |

The correction added object entries for the three invalid targets in `s8`, `s36`,
and `s37`, without changing unrelated statements. That limited preservation result
does not establish semantic preservation inside the edited records.

The reconstruction supplies the car as the carried/handed-over thing and changes
the handover back into a purpose phrase. Although this is closer to the source,
those connections and that modality are missing or wrong in the SPO. It repeats
the malformed evidence phrase and presents Arip as an owner. Inspecting the prose
alone would therefore miss important graph errors.

No saved core or raw response was edited.
