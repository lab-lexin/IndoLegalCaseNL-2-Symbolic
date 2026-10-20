# Sidoarjo source review

Date: 2026-10-20. Reviewer: Codex-assisted inspection; no independent semantic score.
See the [batch review](../../review.md) for settings and cross-case findings.

The initial output passed structural validation: 15 objects, 19 statements, one
combined section, and one group. No correction was called. Read
[the source](01_inputs/packet.json), [accepted SPO](05_final/representation.json),
and [reconstruction](05_final/reconstruction.txt) together.

| Observation | Source | SPO evidence and effect |
| --- | --- | --- |
| Actor/item/origin/time/place are explicitly connected to the taking event. | `p240` | `s3`–`s6`, `s11`–`s13`. Box location and open/unlocked states remain in `s8`–`s10`. |
| Event is incorrectly the physical thing inserted. | `p240`: money is put into the shirt pocket. | `s14`: `o_taking_event --dimasukkan_ke_dalam--> o_shirt_pocket`. This predicate requires the money as the inserted referent; using an event object does not make that SPO meaningful. |
| Explicit intention and its cause are absent. | `p240`: quiet surroundings cause an intention to take the money. | No statement preserves the quiet conditions, intention arising, or their causal link. The earlier development output did retain an intention predicate, so this is not a uniformly improved translation. |
| Important timing is absent. | `p240`: after Friday prayer; noticed while putting the money in the pocket, then searched. | Event time/date remain, but after-prayer and during-insertion relations do not. `s15` only says the taking was noticed. |
| Search target becomes more specific than the source. | `p240` says the takmir searched the defendant's shirt. | `s17` instead targets the shirt pocket. The source's insertion location has been reused as the search target without an explicit statement establishing that narrower search. |
| Cash amount and combined conclusion are retained. | `p240`–`p241` | `s18` finds the cash labelled Rp508,000; `s1`/`s19` retain the combined fulfilled-element conclusion and grounds. The incomplete definition fragment `p239` is not a license to invent a definition. |

The reconstruction puts money into the pocket, although the core says the event
was inserted, and supplies “kemudian” before the search without an explicit
sequence edge. This is gap filling in the verbalization, not proof that the
accepted graph has the right participant and temporal relations.

The combined element remains one section. No separate ownership finding or
unstated legal premise is required for this translation task. No saved core or raw
response was edited.
