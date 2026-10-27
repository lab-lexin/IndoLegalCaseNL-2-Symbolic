# Direct v0.9: five substantive development cases

Executed on 26 October 2026. Four final SRs passed structural validation; one initial
SR was rejected for a reference cycle. Source inspection found substantial translation
errors even in accepted SRs. This is a development review, not an independent semantic
evaluation or a measured accuracy improvement.

## Run boundary and settings

The same original five substantive packets were translated, in their previous order.
Their selected translator inputs are byte-identical to the preceding v0.8 runtime
check. Membership is retained in [selection_manifest.json](selection_manifest.json).
Raw source inputs, requests, responses, corrections and accepted outputs remain separate.

Invocation from the project root:

```powershell
python -u -B -X utf8 scripts/run_batch.py --manifest runs/development/20261025-direct-refactor-five-case/selection_manifest.json --provider gemini --translation-system direct --env-file .env.local --translator-model gemini-3.5-flash-lite --translation-only --temperature 1.0 --prompt-style few-shot --reference-corrections 2 --output-dir runs/development/20261026-direct-v09-five-case
```

Translator v0.9, correction v0.7, SR schema v0.2. The translator uses the two revised
fictional demonstrations. No reconstruction, judge, automated test suite, extra batch
or individual rerun was performed. No prompt or runtime code was changed during this run.

## Structural outcomes

| Case | Initial errors | Final outcome | Correction calls | Reported total tokens |
| --- | ---: | --- | ---: | ---: |
| Bondowoso | 4 | Valid after correction | 1 | 27,367 |
| Wonosari | 1 | Valid after correction | 1 | 17,587 |
| Sukoharjo | 0 | First-pass valid | 0 | 10,988 |
| Bale Bandung | 1 cycle diagnostic | Rejected initial SR | 0 | 9,298 |
| Sidoarjo | 3 | Valid after correction | 1 | 12,497 |

All eight model calls returned HTTP 200 with `STOP`, with no HTTP retries. The batch
finished in about 43.2 seconds, from 04:32:28 to 04:33:11 UTC. It exited nonzero because
one case failed. Four final SRs exist; Bale Bandung has no accepted final SR.

[summary.json](summary.json) records 8 model calls / 8 HTTP attempts, 61,062 input tokens,
16,675 output tokens and 77,737 total reported tokens. Cached input is 15,089 tokens,
already included in input; thinking tokens are unreported. Required usage is complete.

The previous v0.8 runtime check had four structural completions, two first-pass valid
and two repaired. This v0.9 run has four completions, one first-pass valid and three
repaired. The failed case changed from Bondowoso to Bale Bandung. These single
stochastic batches do not establish which prompt has higher semantic accuracy.

## Bondowoso: accepted structure, severely incomplete meaning

Read the [final SR](bondowoso_substantive/20261026T043228Z_ee32542d/05_final/representation.json),
[initial SR](bondowoso_substantive/20261026T043228Z_ee32542d/02_translation/representation.json)
and [edits](bondowoso_substantive/20261026T043228Z_ee32542d/03_corrections/01/edits.json).

Source `p215` defines taking as taking for control and says the goods were not yet in
the taker's control. The generated statements instead include:

```text
s3: o_taking_def --berarti--> o_taking_def
s4: o_taking_def --pengertian_mengambil_adalah--> o_taking_def
s5: o_taking_def --syarat_kekuasaan--> o_taking_def
```

The label is only `pengertian mengambil menurut R. Soesilo`. These self-relations do
not encode the definition or its negative control condition. The same problem affects
the goods definition in `s7`. In `s8`, economic value incorrectly becomes both subject
and target of `tidak_perlu_mempunyai`; the item/concept that has no such requirement
is lost. These defects already exist in the initial translation.

Source `p219` describes climbing, dropping coconuts, transporting them by motorcycle
and an intended return home. `o_taking_method` is merely labeled `cara terdakwa mengambil
buah kelapa`; connecting the taking to this placeholder in `s19` does not preserve
that sequence. Several ownership arguments are likewise absent despite object labels
for certificates, relatives and legal principles.

Source `p243` says the court need not consider the subsequent element because element 3
failed. Generated `s65` is:

```text
o_court --tidak_perlu_mempertimbangkan--> o_element_3_statement
```

This points back to the already examined element-3 conclusion, losing the target
`unsur selanjutnya` and its stated reason.

Correction converted the string target `"4500000"` in `s41` to numeric `4500000`.
It also removed invalid object members from two groups by replacing their membership
with `s9`, `s10`, `s11`. These are self-relations such as
`o_samsud --memberikan_keterangan--> o_samsud`. No claim representing the physical
evidence was added; the repaired basis loses that evidence and does not reconstruct
the stated taking findings. Structural repair therefore adds a separate meaning concern
without repairing the initial semantic defects. Element-2 fulfilment and element-3
nonfulfilment remain expressed, but the intervening reasoning is not faithfully retained.

## Wonosari: useful event links, definitions remain inside labels

Read the [final SR](wonosari_substantive/20261026T043242Z_266e51af/05_final/representation.json)
and [edits](wonosari_substantive/20261026T043242Z_266e51af/03_corrections/01/edits.json).

The same `o_handphone` is reused across all three sections. Taking `s8`-`s11` connects
actor, phone, origin and time. Sale `s31`-`s34` connects seller, phone, buyer and price.
The phone's ownership, absent permission and the three element conclusions remain.
This is a concrete instance of the intended event-property pattern working.

However, source `p217` includes moving an item, bringing it into the actor's control,
and the resulting loss of the owner's control. The output declares:

```text
o_bringing = membawa sesuatu ke dalam kekuasaan pelaku secara nyata
o_result   = mengakibatkan barang berada diluar kekuasaan pemiliknya
s4: o_bringing --mengakibatkan--> o_result
```

Much of the explicit meaning is still a clause inside a label, with no decomposed
actor/item/control relations. The full goods definition is similarly stored in
`o_barang_attr`. This retains wording but falls short of the requested decomposition.
Source `p226`'s different phone description `oppo r` is also not retained separately
from the earlier `oppo seri 5` description.

The sole repair declares `o_melawan_hukum` and replaces the undeclared free string
`secara_melawan_hukum` in `s39` with that ID. It does not replace the target with null
or rewrite other statements. This fixes the reference, while the qualifier-as-object
choice remains a modeling issue for later discussion.

## Sukoharjo: first-pass valid, some roles and affected items are wrong or unlinked

Read the [accepted initial/final SR](sukoharjo_substantive/20261026T043251Z_b55d6387/05_final/representation.json).
There was no correction; the following issues arise in initial translation.

The taking keeps the taxi, actor, date and origin. The intended handover retains Didik
and Hengki as intended recipients, and the joint sale uses one event with both sellers.
The phone request, defendant's agreement, sale share and stated conclusions also appear.

Source `p125` says the defendant drove the taxi and brought it toward Bonoloyo. The SR has:

```text
s9: o_terdakwa --membawanya--> o_tujuan_bonoloyo
```

The predicate contains `nya`, but the taxi is not an argument or an explicit participant
of this carrying relation. The handover and sale likewise lack affected-item edges;
the taxi and unnamed buyer appear only inside their event labels. Nearby declarations
do not supply those graph connections.

Another generated relation is:

```text
s6: o_pengambilan --dengan_cara--> o_andi_susilo
```

Andi Susilo is a person, not the stated method. `s16` also incorrectly says witness
accounts are `diberikan_di` the evidence object. Attribution and grounds for element
conclusions attach to element objects in `s21`/`s22`, `s28`/`s29` and `s46`/`s47`,
rather than the corresponding conclusion statements. These are semantic-role errors
that resolved references do not detect.

## Bale Bandung: initial group/event confusion creates a dependency cycle

Read the [rejected initial SR](bale_bandung_substantive/20261026T043300Z_ddaaf0dd/02_translation/representation.json)
and [validation](bale_bandung_substantive/20261026T043300Z_ddaaf0dd/02_translation/validation.json).

Section Ad 2 correctly distinguishes the two amounts, wallet/bag and their owners.
Ad 3 then uses group `g_taking_3` as though it were the taking event:

```text
s24: g_taking_3 --terjadi_pada_waktu--> o_time
g_taking_3: AND(s24, s25, s26, s27, s28, s29, s30, s31, s32, s33)
```

Thus `g_taking_3 -> s24 -> g_taking_3` is already circular in the initial response.
Other members repeat the same error. No correction was attempted because cycles are
outside the existing reference-only correction eligibility. This was not a transport
failure or a new problem introduced by correction.

The source has differing village wording (`ciranjang` in `p114`, `cihanjuang` in `p116`).
The single `o_location` retains only Cihanjuang, silently discarding the earlier
description instead of preserving the source difference.

## Sidoarjo: references repaired, event roles and a search target remain inaccurate

Read the [final SR](sidoarjo_substantive/20261026T043306Z_73187534/05_final/representation.json)
and [edits](sidoarjo_substantive/20261026T043306Z_73187534/03_corrections/01/edits.json).

The combined section, open/unlocked donation box, quiet setting, intended taking,
insertion into the pocket, discovery and Rp508,000 finding appear. However, some
event relations treat the event as the performer:

```text
s6: o_event_observation --melihat--> o_donation_box
s14: o_action_taking --memasukkan--> o_money
```

The event should identify the observation/insertion with participant properties;
`melihat` and `memasukkan` here put an action in the actor position. Event subjects
alone do not guarantee meaningful SPO roles.

Source `p240` says `para takmir ... menggeledah baju terdakwa`. Generated `s19` instead is:

```text
o_search --terhadap--> o_pocket
```

The pocket was the insertion destination; the explicitly searched object is the shirt.
The quiet setting also lacks its explicit causal connection to the arising intention.

Correction changed two literal strings `"null"` into actual JSON null for unary records,
and declared a referent for `setelah selesai sholat hari jumat`. These repairs did not
erase a meaningful relational target or rewrite the valid search statement; the search
error was already present initially. The source's unfinished definition line `p239`
remains represented only as an uninformative `definisi_unsur` unary statement.

## What this run establishes

The updated prompt loads and the direct path executes. Shared identity and some event
properties work in individual places, but the instructions do not reliably prevent
clause-like object labels, role errors, missing participant links or circular groups.
Accepted reference repair can still change the meaning of a stated basis. The next
discussion should use these exact failures before deciding another prompt/system change.

No independent faithfulness score, reconstruction score, legal correctness claim or
general superiority claim is supported by this batch. All cases remain development
material. Original outputs have not been edited to match the intended representation.
