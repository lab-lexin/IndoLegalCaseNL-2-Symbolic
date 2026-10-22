# Translator v0.8: seven substantive development cases

The authorized translation-only batch completed all seven cases structurally. Two
passed on the initial response; five passed after one reference correction each.
Source review found meaning errors in the initial translations and additional damage
in several corrections. Structural completion does not establish faithful translation.

## Scope and execution

- Original five complete substantive packets: Bondowoso, Wonosari, Sukoharjo,
  Bale Bandung, and Sidoarjo. These are not the earlier Ad 2-only selections.
- Two additional prepared packets: Ciamis 180/Pid.B/2014 (theft) and Sleman
  399/Pid.B/2019 (the selected fraud, participation, and concurrence discussions).
- The other eight newly prepared development packets were not run in this batch.
- Frozen selection: [selection_manifest.json](selection_manifest.json).
- Input provenance checks passed for the selected packets. Review uses the saved
  normalized XML text, not independent verification against the original PDFs.
- Requested and returned model: `gemini-3.5-flash-lite` in every stage.
- Translator/corrector: 0.8/0.7; SR schema 0.2; few-shot with two fictional examples;
  temperature 1.0; maximum output 8,192 tokens; at most two eligible repairs.
- 22 October 2026, 04:39:14-04:40:25 UTC, approximately 71 seconds.
- 12 calls and 12 HTTP attempts: seven translations and five corrections. Every
  response returned HTTP 200 and `STOP`; no transport retry or second repair occurred.
- No verbalization or independent model judging. No automated test suite or smoke
  checks were run. Packet and structural checks belong to the authorized pipeline run.

[summary.json](summary.json) contains outcomes and usage. Each run preserves its
initial translation, diagnostics, correction edits, assembled candidate, and final SR.

## Structural outcomes and source-review findings

| Packet | Initial errors | Repair | Sections / statements | Source-review finding |
| --- | ---: | --- | ---: | --- |
| [Bondowoso](bondowoso_substantive/20261022T043914Z_ac33d86e/review.md) | 28 | One | 2 / 76 | All 28 repaired targets became null, erasing definitions, time, manner, purpose, price, ownership, and reasoning content. The stop decision is also missing. |
| [Wonosari](wonosari_substantive/20261022T043932Z_c76b0166/review.md) | 12 | One | 3 / 49 | Eleven targets became null; another repair changed a claim reference into an event/finding-object reference. Definitions and the explicit unlawfulness qualification were lost. |
| [Sukoharjo](sukoharjo_substantive/20261022T043943Z_762ffb9d/review.md) | 2 | One | 3 / 39 | Repair replaced missing targets with self-relations. The initial SR already misrepresented the engine condition and asserted eating instead of preserving its purpose status. |
| [Bale Bandung](bale_bandung_substantive/20261022T043953Z_7461d8b8/review.md) | 0 | None | 2 / 33 | Shared taking event and inline section boundaries work. The differing source addresses are silently collapsed; conclusion attribution and grounds target element objects. |
| [Sidoarjo](sidoarjo_substantive/20261022T043959Z_3dd7a361/review.md) | 1 | One | 1 / 18 | Open/unlocked states are retained, but repair erases quiet surroundings. The search target becomes a pocket instead of the shirt. |
| [Ciamis 180/2014](ciamis_180_2014_substantive/20261022T044005Z_e4b70d4a/review.md) | 0 | None | 3 / 20 | Useful event/claim links and motorcycle reuse; ownership fallback, permission scope, and subsequent-sale ordering need closer preservation. |
| [Sleman 399/2019](sleman_399_2019_substantive/20261022T044010Z_31202410/review.md) | 30 | One | 3 / 50 | Repair declares 21 objects and resolves references without null erasure. Initial generation nevertheless omits major definitions, royalty promises and conditions, payments, non-arrival/non-payment, and explicit reasoning links. |

These are qualitative, Codex-assisted observations rather than independent gold
annotations or a complete semantic error count. No numerical faithfulness score is assigned.

## Distinguish initial translation errors from correction damage

### 1. The translator still emits undeclared string arguments

Schema-constrained JSON does not constrain a string argument to the IDs declared in
the same response. There were 73 initial reference errors across the batch. Some
targets are ordinary roles/dates; others contain an entire undecomposed statement.

Bondowoso initial `s22` is:

```json
["o_taking_event", "maksud_pengambilan", "untuk_dijual_dan_membeli_obat_neneknya"]
```

The source meaning is partly retained in a string that violates the ID contract and
does not decompose the sale/spending purposes. This is an initial generation problem.

### 2. Restricted repair can still erase or distort the editable content

The scope guard preserved unrelated records. It does not ensure that an authorized
replacement preserves the meaning of its flagged record.

Bondowoso `s22` became:

```json
["o_taking_event", "maksud_pengambilan", null]
```

The declared purpose disappeared. In the same run, `s5` lost `perpindahan_tempat`,
`s13` lost its date/time, and `s36` lost `rp_4_500_000`. These are content-bearing
targets, unlike a legitimate unary statement such as `terbuka` with null.

There were 40 non-null-to-null replacements: 28 in Bondowoso, 11 in Wonosari, and one
in Sidoarjo. Sukoharjo took a different damaging route: `s6` changed from
`[o_andi, peran_sebagai, pengemudi taksi]` to `[o_andi, peran_sebagai, o_andi]`.
Object self-relations pass the structural checks but do not preserve the role.

Sleman's repair demonstrates that reference resolution need not erase targets: it
added 21 referents and replaced 30 arguments. This repairs format, not the omitted
meaning from the initial translation.

### 3. Structurally accepted initial responses still contain meaning errors

Bale Bandung reuses the first location label, which says `desa ciranjang`, in both
sections, although source p116 says `desa cihanjuang`. No repair was involved.

Sukoharjo initial `s7` describes `mesin mobil menyala` using the predicate `terbuka`.
Initial `s9` asserts that Andi performed the eating action; p125 only states eating
as the purpose of leaving. Those errors were outside the flagged reference records.

### 4. The longer non-theft input is summarized instead of fully represented

Sleman's three sections survive, along with names, employment dates, customer counts,
and fulfilment conclusions. However, the 50-statement SR omits substantial explicit
content from p574-p582 and p593-p605: the promised royalty amounts/duration/date,
purchase conditions, individual prices and payments, promised filming and failure to
appear, inability to contact the defendants, and non-receipt of royalties.

Definitions are often reduced to topic relations such as `berpendapat_tentang`, without
the substance of the attributed explanation. The explicit court-ground links in
p584, p597, and p606 are absent. Some source headings are shortened as well.

This response ended with `STOP` and 3,376 output tokens against an 8,192-token limit.
There is no token-limit or timeout event explaining those omissions. The observed
problem is coverage and decomposition, not an interrupted response.

## Comparison with the preceding five-case run

The original five saved passage selections exactly match those in the retained
[v0.7 restricted-edit batch](../20261020-restricted-edits-v07/review.md).

| Packet | Earlier initial errors | Current initial errors |
| --- | ---: | ---: |
| Bondowoso | 17 | 28 |
| Wonosari | 12 | 12 |
| Sukoharjo | 7 | 2 |
| Bale Bandung | 0 | 0 |
| Sidoarjo | 3 | 1 |

Both runs have only Bale Bandung first-pass valid among the original five. These are
structural counts, not semantic quality scores. With one sampled output per case,
temperature 1.0, and both instructions and one demonstration revised, this comparison
does not isolate a causal effect or establish an overall v0.8 improvement.

## Usage

| Stage | Calls | Input tokens | Output tokens | Provider total |
| --- | ---: | ---: | ---: | ---: |
| Initial translation | 7 | 51,668 | 21,160 | 72,828 |
| Reference correction | 5 | 47,983 | 4,338 | 52,321 |
| Total | 12 | 99,651 | 25,498 | 125,149 |

Usage reports are complete for all attempts. Cached input is 24,551 tokens, already
included in input totals. Repairs account for approximately 41.8% of reported total
tokens; that is not a monetary-cost percentage. No price estimate is assigned.

## Implications for the next discussion

1. Prevent an eligible repair from satisfying the reference contract by discarding its
   content or substituting an unrelated existing ID.
2. Improve generation's referent declaration and actual decomposition rather than
   leaving whole definitions or purposes in raw string arguments or object labels.
3. Address complete source coverage on the longer Sleman chunk. Section recovery and
   matching conclusions alone do not demonstrate faithful non-theft generalization.

No prompt, correction-policy, or schema fix was applied in response to these findings,
and no extra quality-retry calls were made. Review annotations are separate from the
retained inputs, requests, responses, and SRs.
