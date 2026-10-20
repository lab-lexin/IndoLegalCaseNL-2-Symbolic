# Five-case restricted-edit correction run

Date: 2026-10-20. Codex-assisted inspection of source, initial SPO, edits, accepted SPO,
and reconstruction. These are development observations, not gold labels or an independent
semantic score. All five cases completed structurally; meaning errors remain.

## What ran

Inputs: the five manually prepared substantive packets in
`data/selection_manifest_substantive.json`. Requested and returned model for every stage:
`gemini-3.5-flash-lite`. Settings: few-shot, temperature 1.0, SR schema v0.2, translator
0.7, correction 0.7 (`reference_edits_v1`), verbalizer 0.5, at most two corrections.
The translator, two fictional demonstrations, and verbalizer were unchanged for this run.

The batch ran from 08:39:46 to 08:40:50 UTC (15:39:46–15:40:50 WIB), about 64 seconds.
There were 14 model-stage calls: five translations, four corrections, five verbalizations.
All returned HTTP 200 and finish reason `STOP`; no HTTP retries or second corrections
were used. Usage: 86,844 prompt tokens, 20,693 output tokens, 107,537 total. The 11,152
cached prompt tokens are already included in prompt usage.

The user explicitly authorized this live batch. No automated tests, smoke tests, or
linters were run during this work item. The batch performed its normal packet and
structural validations.

## Completion and repair results

| Case | Initial reference errors | Repair | Accepted statements / groups | Main inspection finding |
| --- | ---: | --- | --- | --- |
| [Bondowoso](bondowoso_substantive/20261020T083946Z_012f2bb8/) | 17 | One accepted | 82 / 1, two sections | All 17 faulty targets were replaced with `null`, removing substantial explicit content. |
| [Wonosari](wonosari_substantive/20261020T084007Z_23e518a2/) | 12 | One accepted | 41 / 3, three sections | Six missing testimony objects were added; existing statements were preserved. An event is still incorrectly assigned ownership. |
| [Sukoharjo](sukoharjo_substantive/20261020T084020Z_19abe41f/) | 7 | One accepted | 60 / 3, three sections | Seven objects and seven targeted replacements resolve references; intention and claim-attribution errors remain. |
| [Bale Bandung](bale_bandung_substantive/20261020T084035Z_05a020b1/) | 0 | None | 31 / 2, two sections | Source address variation is silently resolved, and the same narrated taking is split into separate event IDs. |
| [Sidoarjo](sidoarjo_substantive/20261020T084043Z_fa7087a5/) | 3 | One accepted | 15 / 0, one combined section | The repair removes the explicit open/unlocked/quiet conditions by changing their targets to `null`. |

All four correction attempts passed their edit-scope and preservation reports. This
means unauthorized record edits were not accepted. It does not mean the permitted
edits preserved meaning. `05_final` contains accepted cores and reconstructions for
all five cases; each attempt remains in its own stage directory.

## Main new finding: repair can erase content inside an editable record

Sidoarjo source `p240` says the donation box was open and unlocked, and the surroundings
were quiet. The initial translation retained those conditions as undeclared string targets:

```text
s2: o_kotak_amal --keadaan--> "terbuka"
s3: o_kotak_amal --keadaan--> "tidak_terkunci"
s8: o_place --suasana--> "sepi"
```

The repair replaced the three targets with actual JSON `null`, without changing the
predicates or declaring the conditions. The graph therefore passes reference checks,
but the conditions disappear. Its reconstruction explicitly says the box's condition
and the surroundings are not detailed, contradicting the supplied source content.

This is not a problem with every use of `null`: a unary SPO such as
`["o_kotak_amal", "terbuka", null]` would retain the stated condition. The problem is
removing a meaningful argument while retaining a predicate that no longer states it.

Bondowoso exhibits the same behavior in all 17 edited statements. Examples:

| Source / statement | Before repair: meaningful but undeclared target | After repair |
| --- | --- | --- |
| `p218`, `s15` | Taking `pada_hari` the specified 26 March 2012 time | `pada_hari → null`; time is lost |
| `p219`, `s16` | Taking `cara_mengambil` by climbing, picking and dropping the coconuts | `cara_mengambil → null`; method is lost |
| `p228`–`p229`, `s56`–`s59` | Witnesses `menyatakan` specific tree-history/age claims | `menyatakan → null`; attributed claim contents are lost |
| `p233`, `s67`, `s69` | Defense allegation and court assessment of the certificate | Both content arguments become `null` |
| `p243`, `s82` | Court need not consider subsequent elements | Target becomes `null`; subsequent elements are no longer identified |

The guard preserves existing IDs and unaffected records, as designed. It cannot establish
semantic preservation within records it permits the model to replace. This run therefore
supports the edit-scope mechanism, while exposing a correction-quality failure.

## Other source/SPO/reconstruction observations

**Bondowoso.** The initial `s22` now preserves that the coconuts had not yet been sold
when the arrest occurred. However, initial `s8` and `s9` make witnesses give themselves,
instead of their testimony. These records have valid references, so reference repair
leaves them unchanged. The source's rejection of unsupported planting testimony in
`p230`, inheritance entitlement and civil-jurisdiction details in `p239`, and reasons for
the prior decision's irrelevance in `p241` remain incompletely represented. Reconstruction
ends with an ambiguous statement that the court need not consider "it" further, rather
than explicitly preserving the source's subsequent-element stopping point.

**Wonosari.** Repair only adds six testimony objects; it does not rewrite any statement.
All three sections complete. The current IDs differ from the preceding run, so current
`s22` is not the same claim as historical `s22`. This is a fresh translation, not a replay
of the old failing output. In current `s15`, `o_pengambilan --milik_dari--> o_medi_widodo`
assigns ownership to the taking event rather than the phone. Reconstruction silently
renders the phone as owned by Medi Widodo. The later ownership section does explicitly
link the phone to its owner. Definitions are also largely stored in object labels,
making their internal argument structure opaque.

**Sukoharjo.** Repair declares missing source-supported terms, requested-car description,
quoted request, and uses of the proceeds; it replaces only the seven flagged records.
The requested vehicle remains distinct from the actual taxi. In Ad 2, `s15`–`s16`
preserve intended handover through `tujuan_penyerahan`; in Ad 4, `s48`–`s49` instead
assert completed handover (`menyerahkan_kepada`) although `p133` again says "untuk
diserahkan". Reconstruction reproduces that completed-handover reading. Attribution
and grounds in `s26`–`s27`, `s34`–`s35`, and `s59`–`s60` still target the element object
rather than the fulfilled-element claim. Whole actions in some new object labels
also leave decomposition questions for further review.

**Bale Bandung.** The source says Ciranjang in `p114` and Cihanjuang in `p116`. One
shared `o_place` label uses Cihanjuang for both; reconstruction repeats that resolution.
`o_taking_1` and `o_taking_2` split the taking narrated across Ad 2 and Ad 3 without an
identity link. The explicit defendant participant is now present, and `s15` correctly
attributes the fulfilled-element statement `s14` to the court. However, the explicit
connection from those facts to fulfillment is not encoded as a corresponding grounds
edge; the reconstruction supplies "Berdasarkan hal tersebut".

**Sidoarjo.** In addition to correction-induced condition loss, initial `s9` says the
defendant's intention is "untuk" the money but omits the intended action of taking it.
`s10` says the defendant inserts the money, while `s11` separately supplies a pocket
without an explicit shared insertion event. The occurrence label in `o_perbuatan`
does retain money and pocket, but it is not linked to `s10`–`s11` as that same action.
After-Friday-prayer timing and the stated quietness-to-intention connection are not
preserved. Reconstruction is awkward where the intention's action was lost.

## What this run establishes and what comes next

The revised correction interface is usable with the configured provider and completes
this batch. It retains raw edits, edit checks, assembled candidates, structural reports,
and preservation reports separately. It does not establish overall quality improvement:
these fresh stochastic translations differ from the earlier run, and there is no
independent semantic evaluation.

The next correction discussion should focus on preserving the content of an invalid
argument while fixing its encoding. Options include reusing/declaring a referent,
decomposing a claim, or moving a unary condition into a meaningful predicate. A blanket
ban on non-null-to-null replacements would also reject legitimate unary reformulations.
Do not treat structural acceptance as a silver-label quality decision.

No prompt, schema, or runtime fix was applied after observing these outputs. No further
model batch was run. Existing run evidence was not rewritten; these review notes are
separate from raw requests, responses, representations, and runtime metadata.
