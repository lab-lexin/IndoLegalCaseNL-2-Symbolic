# Direct v0.10: five-case run and source inspection

A delegated worker ran one translation-only batch on 26 October 2026. The primary
agent inspected all five generated representations, initial validation reports and
correction edits against the selected source. Four SRs passed structural validation;
Bale Bandung was rejected after correction introduced dependency cycles. Serious
meaning errors remain, especially from accepted reference repairs.

## Scope and execution

The [frozen manifest](selection_manifest.json) retains the original five substantive
development packets in order. Their selected translator inputs are byte-identical
to the preceding v0.9 batch. Packet/source validation passed. Settings were direct,
translator v0.10, correction v0.7, SR v0.2, Gemini `gemini-3.5-flash-lite`, few-shot,
temperature 1.0, schema output and at most two eligible reference corrections.

Invocation from the project root:

```powershell
python -u -B -X utf8 scripts/run_batch.py --manifest runs/development/20261026-direct-v09-five-case/selection_manifest.json --provider gemini --translation-system direct --env-file .env.local --translator-model gemini-3.5-flash-lite --translation-only --temperature 1.0 --prompt-style few-shot --reference-corrections 2 --output-dir runs/development/20261026-direct-v010-five-case
```

Started 07:34:33 UTC; finished 07:36:00 UTC, about 86.5 seconds. All 10 calls/HTTP attempts
returned HTTP 200 and `STOP`, without HTTP retries. [summary.json](summary.json) records
83,050 input tokens, 20,841 output tokens and 103,891 total reported tokens. Cached input
is 20,964, already included in input; thinking tokens are unreported. Required usage is
complete. There was no reconstruction, judge, test suite, rerun or code/prompt change.

| Case | Initial errors | Corrections | Final structural result | Total tokens |
| --- | ---: | ---: | --- | ---: |
| Bondowoso | 31 | 1 | Accepted | 35,702 |
| Wonosari | 18 | 2 | Accepted | 26,159 |
| Sukoharjo | 0 | 0 | First-pass accepted | 13,042 |
| Bale Bandung | 6 | 1 | Rejected: correction created cycles | 16,129 |
| Sidoarjo | 1 | 1 | Accepted | 12,859 |

## Bondowoso: invalid free-text targets become false resolved relations

Read the [initial SR](bondowoso_substantive/20261026T073433Z_594d6d84/02_translation/representation.json),
[edits](bondowoso_substantive/20261026T073433Z_594d6d84/03_corrections/01/edits.json)
and [accepted SR](bondowoso_substantive/20261026T073433Z_594d6d84/05_final/representation.json).

The initial translator put meaningful text in string argument slots without declaring
or decomposing it. Correction replaced 31 statements and added no objects or statements.
Representative before/after targets:

| Record | Initial target | Corrected target | Meaning damage |
| --- | --- | --- | --- |
| `s_take_def_3`, predicate `berarti` | `mengambil_untuk_dikuasainya` | `o_taking_concept` | Definition becomes a self-relation |
| `s_taking_time`, predicate `pada_waktu` | `hari_senin_tanggal_26_maret_2012_sekitar_jam_08_30_wib` | `o_coconuts_taking` | The taking's time becomes the taking itself |
| `s_fact_persidangan_6`, predicate `dengan_harga` | `Rp_4_500_000_empat_juta_lima_ratus_ribu_rupiah` | `o_rice_field` | The price becomes the field itself |
| `s_family_8`, subject `o_saksi_jana`, predicate `adalah` | `ibu_tiri_terdakwa` | `o_defendant` | Jana is identified as the defendant rather than their stepmother |
| `s_skip_next_elements`, predicate `tidak_perlu_mempertimbangkan` | `unsur_selanjutnya` | `o_element_3` | The subsequent element becomes the already examined element 3 |

Sources `p218`, `p225`, `p226` and `p243` explicitly supply the date, price, stepmother
relationship and subsequent-element reference. Their loss is not source ambiguity.
The initial strings carried some wording but violated the SR reference contract;
the repair then replaced them with unrelated referents rather than constructing the
required relationships. Both stages contribute distinct failures.

There are also initial decomposition errors. The method in `p219` remains undeclared
clause strings rather than connected climbing/dropping/transport relationships. The
repair substitutes trees, coconuts and motorcycle as methods, losing the sequence.
Generic definition conditions are redirected to the actual coconuts in the case.

A local improvement over v0.9 appears in the goods definition: `s_goods_def_1` and
`s_goods_def_2` express conceptual inclusions, and `s_goods_def_3` correctly makes the
goods concept the subject of `tidak_perlu_mempunyai` economic value. This does not
compensate for the remaining lost definitions and damaged case reasoning.

## Wonosari: six definition targets erased, conclusion qualifications lost

Read the [initial SR](wonosari_substantive/20261026T073459Z_33d6622c/02_translation/representation.json),
[first edits](wonosari_substantive/20261026T073459Z_33d6622c/03_corrections/01/edits.json),
[second edits](wonosari_substantive/20261026T073459Z_33d6622c/03_corrections/02/edits.json)
and [accepted SR](wonosari_substantive/20261026T073459Z_33d6622c/05_final/representation.json).

Source `p217` explains moving an item and the resulting changes of control. The initial
`s2` target is the undeclared string `memindahkan sesuatu dari tempat semula ke tempat
lain`. The first repair changes it to:

```text
s2: o_taking_concept --berarti--> null
```

The same happens to `s3`-`s7`: the taking definition, its consequence, the economic-value
description and physical/nonphysical inclusions lose six meaningful targets. These
are binary relationships, not genuine unary states. Null makes them structurally
acceptable while emptying their content.

The first repair also redirects missing conclusion references to the taking event,
leaving three undeclared qualification targets. The second repair changes `s17`, `s28`
and `s39` to `o_taking_event --memenuhi--> o_element_2/3/4`. This retains an element
satisfaction relation but loses the original proof qualifications, including `secara
sah dan meyakinkan menurut hukum` from `p220`. Attribution now attaches to the event
rather than the conclusion claim.

The phone identity, taking actor/item/origin/time and sale actor/item/price are retained.
However, the unnamed buyer has no explicit graph edge, and permission attaches to the
person instead of the taking. Reference completion is not a faithful-translation pass.

## Sukoharjo: some participant links improved; role and purpose errors remain

Read the [first-pass accepted SR](sukoharjo_substantive/20261026T073518Z_cfcd5ff4/05_final/representation.json).

The taxi now explicitly appears in carrying `s11`/`s45` and the shared sale's
`barang_yang_dijual` edge `s54`. The sale has Didik, Hengki, buyer and price links.
Conclusion attribution uses statement IDs (`s24 -> s23`, for example). These are
local improvements over the preceding output.

But the same incorrect method relation remains:

```text
s6: o_pengambilan --dengan_cara--> o_saksi_andi
```

Source `p125` describes the driver leaving the vehicle with its engine running and
the defendant driving away. Andi is a person, not a method. The intended handover has
item and recipient edges but no explicit purpose link to the driving/carrying action;
`barang_yang_diserahkan` also leaves its intended status unclear. The source's `untuk
diserahkan` connection must remain represented. The spending purpose remains an
entire activity description inside `o_penggunaan_uang` rather than decomposed edges.

## Bale Bandung: the repair creates the rejected cycle

Read the [initial SR](bale_bandung_substantive/20261026T073531Z_f8f7c558/02_translation/representation.json),
[edits](bale_bandung_substantive/20261026T073531Z_f8f7c558/03_corrections/01/edits.json)
and [repaired validation](bale_bandung_substantive/20261026T073531Z_f8f7c558/03_corrections/01/validation.json).

The initial graph has six invalid group members: witness, defendant-account and
evidence objects placed inside groups. It has no initial cycle diagnostic. Correction
replaces their membership with the finding statement:

```text
g_facts contains s_witness_source
s_witness_source now contains s1
s1: g_facts --mengungkapkan--> o_taking
```

This creates `g_facts -> s_witness_source -> s1 -> g_facts`, with analogous cycles for
the other evidence sources and the second section. Edit shape, scope and preservation
checks passed; the assembled graph failed cycle validation. No second correction was
eligible and no final SR was written. This differs from v0.9's initially circular graph.

The initial output also creates `o_taking_2` just for the next element discussion,
despite repeating the same taking, and retains only the earlier village description
Ciranjang while the next source passage says Cihanjuang. Reuse and source-description
scope remain imperfect.

## Sidoarjo: event roles and causal link improve; searched item still absent

Read the [accepted SR](sidoarjo_substantive/20261026T073548Z_062a5ed6/05_final/representation.json)
and [edits](sidoarjo_substantive/20261026T073548Z_062a5ed6/03_corrections/01/edits.json).

The initial translation now uses:

```text
s6:  o_event_observation --objek_yang_dilihat--> o_donation_box
s13: o_action_taking --barang_yang_dimasukkan--> o_money
s10: o_atmosphere --menyebabkan_timbulnya--> o_intent
```

These improve the v0.9 event-as-actor errors and retain `suasana sepi sehingga timbul
niat` from `p240`. The one correction declares the missing prayer referent for `s4`
and preserves its temporal relationship.

However, `s18` makes the search target `o_defendant`. Source `p240` explicitly says
`menggeledah baju terdakwa`. The shirt survives in the search label but has no explicit
searched-item edge. The pocket is no longer the target, but the specific source meaning
is still not represented. The intended taking's content also remains largely inside
`o_intent`'s label, and finding Rp508,000 is linked with `o_search --menemukan--> ...`,
which still gives an event a performer-style predicate.

## Interpretation and next boundary

The same four cases completed structurally as in v0.9, with only Sukoharjo first-pass
valid. This run used ten calls instead of eight and about 33.6% more reported tokens.
Those are observed batch costs, not a controlled estimate of prompt efficiency or
semantic accuracy. Local graph improvements coexist with severe reference-repair damage.

The primary distinction for later staged work is now concrete: initial translation
often leaves meaningful clause strings undeclared/undecomposed; correction then erases
or substitutes that content to satisfy references. A staged system must expose and
consume its referent/decomposition records, while validation must not be mistaken for
semantic acceptance. No staged implementation or correction-policy fix was made here.
This source inspection is researcher-assisted development evidence, not independent gold.
