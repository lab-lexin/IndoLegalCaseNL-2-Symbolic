# Five-case event-object development run

Date: 2026-10-20. Reviewer: Codex-assisted source/SPO/reconstruction inspection.
These are development observations, not independent gold labels or a semantic
accuracy score. Four cases completed the pipeline; each still has meaning or
representation problems. Wonosari has no accepted final representation.

## What ran

The five substantive packets in `data/selection_manifest_substantive.json` were
translated with schema v0.2, then structurally checked, corrected when eligible,
and verbalized from the accepted core alone. Both requested and returned model
versions were `gemini-3.5-flash-lite` for every stage.

Settings: few-shot, temperature 1.0, schema-constrained translation/correction,
translator prompt 0.7, correction prompt 0.6, verbalizer prompt 0.5, and at most
two reference corrections per case. The two demonstrations were fictional
examples, not the corrected answers for these judgments.

The batch ran from 02:00:18 to 02:01:35 UTC (09:00 WIB), about 77 seconds.
There were 12 model-stage calls: five translations, three corrections, and four
verbalizations. Every provider request returned HTTP 200 with finish reason
`STOP`; Wonosari failed local representation validation, not the API call.
Recorded usage totaled 72,243 prompt tokens and 26,023 output tokens (98,266
total). Cached-token counts are included in prompt usage, not added again.

## Results at a glance

| Case and detailed review | Initial reference check | Corrections | Pipeline result | Main source-review finding |
| --- | --- | --- | --- | --- |
| [Bondowoso](bondowoso_substantive/20261020T020018Z_0139ac38/review.md) | 10 undeclared references | 1 accepted | Completed; 2 sections, 65 statements | Event links improve, but important reasoning is omitted and the stopping conclusion refers to the wrong element. |
| [Wonosari](wonosari_substantive/20261020T020043Z_41842db9/review.md) | 5 undeclared references | 1 rejected | Failed; no accepted core or reconstruction | Correction fixes missing object declarations but changes an unrelated statement into a self-reference. |
| [Sukoharjo](sukoharjo_substantive/20261020T020054Z_fcd6ee21/review.md) | 3 undeclared references | 1 accepted | Completed; 3 sections, 40 statements | Joint sale is connected well; intended handover, requested-car details, and evidence relations are mishandled. |
| [Bale Bandung](bale_bandung_substantive/20261020T020111Z_f7e32896/review.md) | Valid | 0 | Completed; 2 sections, 31 statements | Claim attribution improves; the source's Ciranjang/Cihanjuang variation is silently resolved. Actor remains only in the event label. |
| [Sidoarjo](sidoarjo_substantive/20261020T020119Z_219a0c72/review.md) | Valid | 0 | Completed; 1 combined section, 19 statements | The event is incorrectly made the thing put into the pocket; explicit intention and timing are lost. |

“Completed” means a structurally accepted core and reconstruction were produced.
It does not mean the source was translated faithfully. In the failed Wonosari
case, observations below refer to unaccepted attempts only.

## What the new event approach does and does not solve

Sukoharjo now connects Didik and Hengki to one sale event, and connects that event
to the car, buyer, and Rp22,000,000 price (`s15`–`s19`). Previously the sale claims
named sellers and a buyer without identifying the sold item. Bale Bandung now
attributes the fulfilled-element claim (`s13`) to the court in `s14`; the earlier
run attributed the element object itself. These are concrete improvements in
the connections being represented.

Using an event object does not by itself ensure correct SPOs. In Sidoarjo `s14`
says `o_taking_event --dimasukkan_ke_dalam--> o_shirt_pocket`. Source `p240` says
the money was put into the pocket. An event may have a location or destination,
but it is not the physical thing being inserted. The translator must still
choose the referent required by each predicate.

Some relations are also present only in object labels. Bale Bandung names an
event “pengambilan uang oleh terdakwa” but supplies no separate defendant object
or actor relation. The prose can recover the actor from that label, while an SPO
traversal cannot access it as a participant edge. This is a decomposition gap,
not a claim that the actor's words disappeared entirely.

## Meaning preservation remains the main problem

Bondowoso `p220` explicitly says the coconuts had not yet been sold before the
arrest. That negative sale status is absent. Instead, `s24` says the taking was
stopped by the arrest, although the source separately describes the taking as
completed. At the end, `p243` says subsequent elements need not be considered
after element 3 fails; `s65` incorrectly makes element 3 itself the element that
need not be considered. Both errors survive into the reconstruction.

Bondowoso's ownership section loses substantial explicit reasoning: the tree
counts and ages (`p229`), rejection of unsupported planting testimony (`p230`),
the conditional certificate assessment and dismissal of the defense (`p233`),
inheritance entitlement and civil jurisdiction (`p239`), and the stated lack of
effect of a prior criminal decision with its reason (`p241`). Statements such as
“court --berpendapat_mengenai--> prior decision” preserve the topic, not the
opinion and grounds. The accepted correction only repairs reference declarations;
it does not repair these earlier translation omissions.

Sukoharjo drops the requested car's “tanpa BPKB” and “Avanza Veloz” descriptions
(`p132`). It uses the actual taxi as the request target, and turns the source's
intended handover (“untuk diserahkan”) into completed handover predicates
(`s13`–`s14`). It also asserts that witness testimony was obtained “di” the physical
evidence (`s20`), rather than representing the stated evidential connection.

Bale Bandung uses Cihanjuang for both sections, although `p114` says Ciranjang
and `p116` says Cihanjuang. Sidoarjo omits the quiet surroundings causing the
intention to take money, the after-prayer timing, and discovery during the
insertion into the pocket (`p240`).

## Wonosari: the correction introduced a new error

The initial `s22` was valid in itself:

```text
s21 --dinyatakan_oleh--> o_court
```

Only `s1`–`s5` had undeclared references. The correction added five object entries
and fixed those references, but also rewrote `s22` as:

```text
s22 --dinyatakan_oleh--> o_court
```

Because this is statement `s22` referring to itself, validation reports
`cyclic_statement_or_group_reference`. This was a newly introduced error in an
unaffected record, not the original missing reference surviving a repair.

The current pipeline stops on cycles because they are outside its narrowly
defined reference-repair errors. A maximum of two corrections does not mean
every failure receives a second attempt. Shape/cycle rejection occurs before
the preservation check here, so `preservation_valid` is `null`; it does not mean
preservation passed. The raw and corrected attempts remain saved, with no
verbalization or accepted `05_final` output.

## Reconstruction must be checked separately

Sukoharjo's reconstruction says the defendant took the car toward Bonoloyo
“untuk diserahkan.” The core instead has completed handover predicates and no
item link for those handovers or the carrying relation (`s12`–`s14`). The prose
supplies the plausible car and a purpose reading. It happens to move closer to
the source, but that fluency conceals the graph's missing links and modality error.

Sidoarjo similarly verbalizes money going into the pocket even though `s14` makes
the event the inserted thing. These observations support inspecting source → SPO
directly before judging the reconstructed prose. Source-free input prevents
direct access to the source; it does not prevent the verbalizer filling gaps.

## Artifact and input checks

- All five translator inputs contain exactly their selected passage/context IDs
  and text. Corrected case answers and review annotations are absent. Actual
  prompts identify only the two packaged synthetic demonstrations.
- All four accepted final cores are byte-identical copies of their accepted
  attempts. Verbalizer input JSON and its user-message JSON equal that core
  exactly, with no source text or review appended.
- Hashes of the previous 2026-10-14 batch, all 10 packet JSONs, all five source
  XMLs, and the six corrected-reference JSONs match the pre-run snapshot.
- The configured credential value was checked against the 132 generated files
  before these review notes were written: no matches. Credential values were
  not printed.
- Original requests, responses, validations, and representations were retained
  unchanged. Review notes are separate; no runtime metadata was rewritten to
  claim semantic evaluation.

## What to discuss next

The observed problems are expressible with the current SPO format. Start with
correct participants and referents, preservation of explicit intention/negation,
and complete source coverage. Separately decide how narrowly scoped correction
should handle a newly introduced cycle or unrelated mutation. Reconstruction
also needs to preserve graph gaps rather than quietly repair them.

No prompts, schema, or runtime code were changed after this run, and no extra
model reruns were made. This single development comparison at temperature 1.0
does not establish an overall quality improvement or a held-out result.
