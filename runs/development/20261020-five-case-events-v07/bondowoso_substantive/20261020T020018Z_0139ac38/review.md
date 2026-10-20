# Bondowoso source review

Date: 2026-10-20. Reviewer: Codex-assisted inspection; no independent semantic score.
See the [batch review](../../review.md) for settings and cross-case findings.

The pipeline completed after one correction: 54 objects, 65 statements, two
sections, and no logical groups. The correction added 10 object entries and
changed only the 10 initially flagged statements. It fixed undeclared references;
it did not repair the translation's earlier meaning problems.

Read [the source](01_inputs/packet.json), [accepted SPO](05_final/representation.json),
and [reconstruction](05_final/reconstruction.txt) together.

| Observation | Source | SPO evidence and effect |
| --- | --- | --- |
| Taking has linked actor, item, count, time, and origin. | `p218`–`p219` | `s9`, `s14`–`s17`; eight coconuts are identified. |
| Generic definition is made case-specific. | `p215` describes goods before the thief controls them. | `s4` uses the case's `o_coconuts` in that definition. |
| Several whole claims/actions are stored as labels. | `p219`, `p233`, `p237`, `p240` | `o_climbing_action`, `o_fake_certificate_claim`, `o_not_strangers_opinion`, and `o_family_theft_opinion` retain prose rather than decomposed claim relations. This is partial textual retention, not complete omission. |
| Explicit negative sale status is missing; the interrupted action changes. | `p220`: intended sale and medicine purchase, but arrested before sale. | `s22` preserves intention, but no relation says the sale had not happened. `s24` says the taking was stopped by arrest; `s23` does not clearly retain the planned status of the proceeds' use. |
| Ownership reasoning is substantially incomplete. | `p229`–`p233` | Tree counts/ages and eight coconuts from three trees are absent; rejected planting testimony and its grounds are absent. `s52`–`s53` only name the defense and certificate assessment without the court's conditional evidential assessment or dismissal. |
| Cultivation targets the wrong referent. | `p228`–`p230` concern working the field. | `s47`–`s49` target the combined tree/location object rather than a distinct field referent; the reconstruction says the coconut tree was worked. |
| Entitlement, jurisdiction, and a prior decision's effect are missing. | `p239`, `p241` | Joint-property owners remain in `s58`–`s59`, but the defendant's entitlement and civil-judge jurisdiction do not. `s62` says the court has an opinion about a prior decision, without “does not affect this case” or the different-offence/object reason. |
| Final stopping conclusion has the wrong subject. | `p243`: after element 3 fails, subsequent elements need not be considered. | `s63` correctly retains failure of element 3; `s65` incorrectly says element 3 itself need not be considered further. |

The reconstruction repeats the incorrect interrupted-taking and stopping-element
claims, and reduces several ownership passages to mentions of topics. A fluent
paragraph therefore does not establish preserved reasoning.

The normalized source also has ambiguous unpunctuated names. The output treats
“Muridan alias P. Niwati Mulyadi” as one buyer label and splits “Moh Samsud Ahmad
Bakir” into named witnesses. These readings need source-sensitive review, not
silent assumption that identity has been settled. The original PDF is not verified
by this packet.

No saved core or raw response was edited. The findings require translation review;
reference correction is not a general meaning-repair stage.
