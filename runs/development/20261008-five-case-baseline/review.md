# Five-case development batch: references fixed, meaning still needs work

All five selected Ad 2 packets completed automatic translation and source-free model
reconstruction on 8 October 2026. One passed initial structural validation, three passed
after one correction, and one needed two corrections. This is one development attempt
per packet, not a held-out evaluation or a measured semantic accuracy result.

The settings were identical: `gemini-3.5-flash-lite` for every stage, temperature 1.0,
few-shot translator v0.4, reference correction v0.3, verbalizer v0.2, schema v0.1, and at
most two correction calls. The selected source passages and synthetic translator examples
were unchanged. Five packets / 25 slices passed source-file hash and exact-slice checks;
original PDFs have not been verified. See [summary.json](summary.json) for settings and
run paths. The active [batch runner](../../../scripts/run_batch.py) uses explicit local configuration; it is a new runner, not the historical script used for this batch.

| Case | Initial reference errors | After correction 1 | After correction 2 | Reconstruction |
| --- | ---: | ---: | ---: | --- |
| Bondowoso | 12 | 0 | Not needed | Saved |
| Wonosari | 6 | 2 | 0 | Saved |
| Sukoharjo | 1 | 0 | Not needed | Saved |
| Bale Bandung | 0 | Not needed | Not needed | Saved |
| Sidoarjo | 2 | 0 | Not needed | Saved |

Each attempted correction passed the preservation check: existing IDs and object labels
survived, and statements/groups without reported errors remained unchanged. Originals
were retained separately. A valid graph can still carry a poor translation.

## What the correction change actually fixed

The previous module sent correct feedback and stopped correctly, but allowed only one
full-output correction. That correction could introduce a new dangling reference and
leave the run unfinished. Version 0.3 supplies a declared-ID inventory, restricts edits
to erroneous records plus necessary additions, and audits newly added references.
Python independently checks the preservation restriction and every structural constraint.
One further correction is allowed only for remaining reference errors, using the latest
output and freshly computed feedback.

Wonosari demonstrates why the second attempt matters. Its initial output had four
undeclared definition targets and two people used as group members. Correction 1 fixed
those errors but introduced `s17` and `s18` targeting undeclared `keterangan`. Correction 2
received those two new errors, declared testimony referents, and passed. Neither the
initial failure nor the failed first correction was overwritten. This validates that
feedback flow for this run; it does not guarantee future repairs succeed.

## What source comparison found

These observations are AI-assisted inspection, with researcher confirmation pending.
They are not independent annotations, exhaustive correctness judgments, or semantic
scores. Each run's `human_review.md` records passage and statement IDs.

**Bondowoso.** Quantities, taking, intended sale, non-sale, arrest/report, and the element
outcome survive. However, `s5` and `s6` separately state completion and movement without
encoding the source's `apabila` condition (p216). The verbalizer supplies that condition
in prose. General definitions also become case-specific statements about `barang bukti`
and the defendant. The graph has no link from `s31` to the stated movement grounds, and
`g1` has no inbound reference. The reconstruction supplies a fluent reason anyway.
Witness/evidence attribution, the grandmother/medicine link, and some temporal relations
are missing. Ahmad Bakir appears in the reconstruction despite having no incident link
in the core. A plausible reconstruction can hide incomplete representation.

**Wonosari.** The phone, IMEI, date/time, house, address, court attribution, and conclusion
are preserved. `s12`/`g2` connect the incident to testimony statements, and `s16` links the
conclusion to that basis. The explicit agreement between the testimonies is omitted
(p219). Definition clauses remain whole sentences inside object labels `o_arti_1`–
`o_arti_4`; their meaning is readable to the verbalizer but not decomposed into reusable
relations. The source's equivalence wording in p217 is partly changed into causation
in `s3`. Structural correction alone does not address these choices.

**Sukoharjo.** The defendant takes/drives the car, while Didik and Hengki sell: the actors
are distinguished. Date, taking location, car identity/owner, price, and the court outcome
survive. But `s10`–`s14` do not identify the car as the thing carried, handed over, or sold.
The verbalizer supplies those links from narrative plausibility. The witness/evidence
basis in p124 is omitted even though unused objects name those sources. The purpose
wording `untuk diserahkan` becomes an asserted completed handover, and sequence/location
links around the driver's meal are incomplete. These are translation issues, not
undeclared-reference errors.

**Bale Bandung.** This was the first-pass structural success. The two sums, their separate
containers, container owners, shared time/place, spousal relation, and court outcome are
preserved. The translator keeps ownership of the wallet/bag as stated rather than
silently assigning ownership of each sum. The evidentiary basis is less precise:
`s1`/`s2` use `bagian_dari` instead of an explicit basis relation, and `o_facts` is not
linked directly to the concrete taking statements. `g1` groups evidence-source statements
and taking statements together as grounds. The reconstruction reads well, but the
strength of these graph links still needs researcher review.

**Sidoarjo.** Date/time/place, the open/unlocked box, intention, pocketing, discovery,
search, Rp508,000, and the element outcome survive. The explicit `setelah selesai sholat
hari Jumat` is omitted (p240). `s8` becomes `[o_suasana, berstatus, o_suasana]`: valid
references, but a poor statement of the quiet setting. The source's causal link from that
setting to intention is absent. `o_perbuatan` contains a whole action label instead of
linking discovery to `s10`; the exact timing of being noticed while pocketing is lost.
The incomplete p239 introduction is not filled with a fabricated legal definition,
which respects the source boundary.

## What this means for the next iteration

The module can now finish this five-case batch without bypassing reference validation.
The immediate next translation targets are explicit links already present in the text:
conditional/causal/temporal relations, the item involved in each action, testimony
agreement, and links from the stated grounds to the court conclusion. Keep the same
three-container schema while improving how the translator uses it.

Do not use fluent reconstructed prose as the sole correctness check. Compare source to
SPO first, then SPO to reconstruction. The verbalizer can supply plausible links that the
graph never represented. Freeze this batch as development evidence; any revised prompt
needs a separately saved batch rather than overwriting these outputs.
