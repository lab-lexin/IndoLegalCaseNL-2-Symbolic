# The symbolic representation (SR v0.2)

The SR keeps the explicit content and stated connections of a court's reasoning in
small, readable statements. Every workflow produces this same format: a0 writes it
directly, the others write property trees that code compiles into it. A separate model
writes the SR back into Indonesian without seeing the source (see
[EVALUATION.md](EVALUATION.md)).

The SR represents what the court said. It does not add legal inference, missing
premises or a verdict.

## Format

Two root fields: a shared `objects` dictionary and ordered element `sections`.

```json
{
  "objects": {
    "terdakwa": "Terdakwa",
    "handphone": "1 (satu) unit handphone",
    "medi": "saksi Medi",
    "ev_pengambilan_01": "pengambilan handphone",
    "e2_unsur": "unsur mengambil sesuatu barang"
  },
  "sections": [
    {
      "id": "e2",
      "heading": "Ad.2 Unsur mengambil sesuatu barang",
      "statements": [
        {"id": "s1", "spo": ["ev_pengambilan_01", "dilakukan_oleh", "terdakwa"]},
        {"id": "s2", "spo": ["ev_pengambilan_01", "barang_yang_diambil", "handphone"]},
        {"id": "s3", "spo": ["handphone", "milik", "medi"]},
        {"id": "s4", "spo": ["e2_unsur", "telah_terpenuhi", null]}
      ],
      "groups": [
        {"id": "g1", "operator": "AND", "members": ["s1", "s2"]}
      ]
    }
  ]
}
```

This example passes the structural checks in
[checks/final_sr/structure.py](../spo_legal/checks/final_sr/structure.py); the parser is in
[representation/schema.py](../spo_legal/representation/schema.py).

### Objects

`objects` maps an ID to a label for everything the reasoning discusses: people, items,
places, times, concepts and events. Reuse an ID when the text clearly means the same
referent; keep different referents apart, and leave an unclear reference unresolved.
A possession or part stays distinct from its owner. Labels name things; relationships
go into statements.

An event (one particular taking, sale or arrest) is an ordinary object whose ID starts
with `ev_`. Its participants and circumstances attach to it. Declaring an event does
not assert that it happened: an intended, negated or disputed event keeps that status
in its statements.

### Statements

A statement is `{"id", "spo": [subject, predicate, target]}`.

- The subject is an object, statement or group ID.
- The predicate is an Indonesian relation name, such as `dilakukan_oleh` or
  `belum_sempat_dijual_sebelum`. It carries the source's qualification, negation or
  modality; a qualifier inside an ID does not count.
- The target is a declared ID, a number, or JSON `null` when there is no second
  argument (`["e2_unsur", "telah_terpenuhi", null]`).

IDs are unique across the whole SR, and references must resolve without cycles.

A statement can itself be a subject, when the source talks about a claim: who stated
it, on what grounds, how sure it is.

```text
s_conclusion: e2_unsur --terpenuhi--> null
s_by:         s_conclusion --dinyatakan_oleh--> majelis
s_grounds:    s_conclusion --berdasarkan--> g_reasons
```

### Groups

A group is `{"id", "operator": "AND" | "OR", "members": [...]}`. Members are statement
or group IDs, never bare objects. AND records claims the source combines, OR a stated
alternative. A group asserts no order, cause or legal sufficiency.

### Sections

One section per element of the charged article, in the court's order, with the
prepared heading. A section says where content belongs in the reasoning; it is not a
proposition. References may cross sections, but an earlier statement is not a ground
for a later conclusion unless the source connects them.

## Conventions

- Keep who did or said what, the affected item, and identity links the text supports.
- Keep negation, intention versus completion, permission, time, quantity,
  attribution, and stated causes or conditions, attached to what they qualify: an
  event's time to the event, an item's owner to the item, a claim's source to the claim.
- Temporal direction follows the relation, not the order of the text.
- Keep definitions as definitions and findings as findings; a general explanation does
  not become a fact about this defendant.
- Keep a conclusion and its stated grounds as separate statements, connected only when
  the source connects them.
- An unproved proposition is not a proposition stated to be false.
- Keep the corpus marker `_unk_` wherever the source has it.

One sentence can need several statements, and several sentences can share referents.
The aim is kept meaning and connections, not a statement count.

## Where it comes from

The format adapts the construction ideas of Nugroho, Krisnadhi and Saptawijaya (2025),
*Large Language Model-Based Extraction of Logic Rules from Technical Standards for
Automatic Compliance Checking*, Jurnal RESTI 9(2), 343-356,
[doi:10.29207/resti.v9i2.6285](https://doi.org/10.29207/resti.v9i2.6285):

| Paper idea | Use here |
|---|---|
| Objects, relations and values (§2.4) | Referents and their properties or relationships |
| Atomic SPO statements (§2.5) | Small statements with consistent references |
| Shared objects and variables (Figure 4) | One ID for one referent across statements |
| Qualified relation names (Figure 4, Table 7) | Qualification kept inside the predicate |
| Structured JSON before executable rules (§2.6) | Inspectable output before reconstruction |

The JSON containers, statement references, `ev_` events and element sections are this
project's own. The event pattern follows Noy and Rector (eds., 2006), *Defining N-ary
Relations on the Semantic Web*, W3C Working Group Note, Pattern 1
(<https://www.w3.org/TR/swbp-n-aryRelations/>).

## Limits

An SR that passes every structural check can still lose or change meaning: the checks
prove the shape and the references, not faithfulness. Two predicates with opposite
wording are not linked by any rule, so the SR supports no automatic contradiction check.
