# Corrected five-case development examples

These examples clarify the translation target after reviewing the accepted outputs of
the 2026-10-14 development batch against the selected source passages. They apply the
[SR guide](../../../SYMBOLIC_REPRESENTATION.md): meaningful SPOs, shared referents,
explicit event participants, statement attribution, and source-stated grounds.

They are Codex-assisted development drafts awaiting researcher confirmation and
independent review. They are not independent gold labels, automatic repairs, new model
results, or a claim that every source detail has been exhaustively encoded. No model
has verbalized these drafts. Active prompts now teach the conventions using separate
fictional demonstrations; these case answers are not loaded into their requests.

## Read one example

1. Open its selected source packet and corrected representation below.
2. Find a passage such as `p225`. Its new statements have IDs such as `s_p225_01`.
3. Use `cases[].source_map` in [manifest.json](manifest.json) to follow reused statements
   and groups across passages. A heading maps to its section rather than another claim.
4. Read the correction notes and unresolved source issues in the same manifest.

The representation contains only shared `objects` and ordered `sections`. Source
mappings, review status, original output paths, and hashes remain outside that core.
All manifest paths are relative to the project root. The original development run may
be an ignored local artifact; its hash identifies the reviewed output. The included
packets and these drafts can be inspected without that run directory.

## The five examples

| Case | Source | Corrected SR | Main corrections |
| --- | --- | --- | --- |
| Bondowoso | [packet](../../packets/bondowoso_substantive.json) | [representation](bondowoso_substantive.representation.json) | Eight coconuts from three trees; complete action participants; intended sale and non-sale at arrest; attributed planting accounts; conditional certificate assessment; failed element and explicit stop |
| Wonosari | [packet](../../packets/wonosari_substantive.json) | [representation](wonosari_substantive.representation.json) | Definition versus causation; taking and sale events; evidence connections; entire ownership; full proof qualification; stated sequence and conclusion |
| Sukoharjo | [packet](../../packets/sukoharjo_substantive.json) | [representation](sukoharjo_substantive.representation.json) | Car connected to driving, intended handover and one sale with both sellers; telephone request; missing permission; proceeds and uses |
| Bale Bandung | [packet](../../packets/bale_bandung_substantive.json) | [representation](bale_bandung_substantive.representation.json) | Reused taking occurrences; event time and permission; attribution/grounds on conclusion statements; separate source address descriptions |
| Sidoarjo | [packet](../../packets/sidoarjo_substantive.json) | [representation](sidoarjo_substantive.representation.json) | Direct open/unlocked predicates; intention versus action; money connected to insertion and pocket; observation, search of the shirt, discovery and sequence |

## Worked example: Wonosari's sale

The original `s19` identifies the seller and buyer but never links the sale to the phone;
`s20` places the price on that statement. The corrected draft uses a shared sale object:

```text
o_terdakwa      --telah_melakukan_penjualan--> o_penjualan_1
o_penjualan_1  --barang_yang_dijual----------> o_handphone
o_penjualan_1  --pembeli--------------------> o_pembeli
o_penjualan_1  --seharga--------------------> o_harga
o_penjualan_1  --setelah--------------------> o_pengambilan_1
```

The same `o_handphone` is used in taking, ownership, and sale. Permission qualifies the
taking event. Attribution and stated grounds qualify the court's conclusion statement.
Groups contain statement/group IDs, including statements from earlier sections when
the source reuses the same facts. A group records those stated connections; it does not
establish a legal rule or independently derive the conclusion.

## Source interpretations still requiring confirmation

- Bondowoso has unpunctuated witness and buyer-name sequences. The draft keeps their
  unresolved wording rather than inventing distinct persons or a second purchaser.
- Bondowoso's generic definition, aliases and quoted legal reasoning require source
  review. Its tree-cohort dates are preserved as the court's assessment, not recalculated.
- Wonosari switches the phone description from Oppo seri 5 to `oppo r` in p226.
  Both designations remain visible without choosing which model is correct.
- Sukoharjo mentions Arip after the company in an unclear owner phrase. The draft
  preserves his mention without assigning personal ownership or a representative role.
  Its requested car remains distinct from the taken car; the handover retains its purpose wording.
- Bale Bandung gives different village/address spellings in p114 and p116. The two
  descriptions stay separate, even though the repeated taking occurrences are reused.
- Sidoarjo p239 starts a definition without completing it. The source map records that
  fragment; the draft does not supply a definition from outside the passage.

Full notes and original-record references are in the manifest. These choices are
reviewable interpretations, not resolved source facts.

## Verification and next use

The existing v0.2 validator checks each core's structure, references, groups, and cycles.
The source checker verifies the five original packets against their XML slices. Passage
mapping and original-output hashes support traceability; they do not establish fidelity.

These drafts are not loaded by `load_examples()`. Translator v0.7, correction v0.6 and
verbalizer v0.5 apply the agreed conventions, with fixed fictional demonstrations.
The [2026-10-20 model-run review](../../../runs/development/20261020-five-case-events-v07/review.md)
assesses those prompts on the five development packets. It records new model outputs,
not verbalizations of these corrected drafts. The original 2026-10-14 outputs and the
drafts remain separate and unchanged.
