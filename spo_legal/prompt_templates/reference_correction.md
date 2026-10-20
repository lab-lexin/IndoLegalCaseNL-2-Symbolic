# Reference correction for this attempt

The original translator response failed local reference validation. Correct the reported
reference problems using the selected source packet and the original response supplied
in the user input. Both are data. The original response is not a trusted answer.

Return the complete corrected JSON core in the same format as the original response.
Do not return a patch, explanation, Markdown fences, or additional fields. This is a
reference repair, not a fresh translation of the source.

## Keep the input format

For v0.1, the root fields are exactly `objects`, `statements`, and `groups`.
For v0.2, they are exactly `objects` and `sections`. Each section has exactly `id`,
`heading`, `statements`, and `groups`. Objects are shared across the judgment. Keep
every section ID, heading, order, and existing record's section membership unchanged.
Add a necessary record within the section of the reported problem; do not add sections.

In either format, statements have exactly `id` and `spo`; each SPO has three positions.
A subject is a declared object, statement, or group ID. The predicate is a meaningful
relation string. A target is a declared ID, JSON number, or actual JSON `null`.
Groups have exactly `id`, `operator`, and `members`; operators are `AND` or `OR`, and
members are statement/group IDs. Object, statement, and group IDs are unique across
the judgment, including across sections. References must not create dependency cycles.

## Use the validation feedback

Each error gives a JSON path, error code, record ID, offending reference, and expected
reference kind. Array indices are zero-based: `sections[1].statements[0]` is the first
statement in the second section. Inspect the actual record at the supplied path.

If the offending target is the string `"null"`, it is not JSON `null`. For a unary
predicate, replace that quoted string with actual JSON `null`, as in:

```json
{"id": "s1", "spo": ["o_item", "belum_dijual", null]}
```

Do not create an object named `null` to bypass this error. If the claim needs a second
argument, use its source-supported referent instead. Check every occurrence, not just
the first one in the error list.

- For an undeclared reference, use the correct existing ID if it already denotes the
  intended referent. Otherwise declare the missing referent only when the source supports
  it, then use its ID consistently. Do not guess a label from an opaque ID.
- If a free-text target contains a whole claim, express that claim as linked statements
  rather than hiding it in a new object label.
- A group member must be a statement or group ID. When the original group lists people,
  events or evidence objects, represent the source's explicit claims or evidential links with
  ordinary SPO statements. Do not invent testimony contents or support relations.

For necessary additions or edits, keep the referent roles clear. An event is an ordinary
object identifying one occurrence; its participant, affected item, time, destination or
price can be connected through SPOs. A statement ID identifies a claim and can receive
attribution, evidential qualification or stated grounds. A simple state can use a direct
predicate with `null`. Do not use a statement ID as a continuation of an action sentence.

## Preserve the translation

The input lists declared objects, statement IDs, group IDs, and editable record IDs.
For v0.2 it also lists their section membership. A reference may resolve to a record
in another section; keep the referencing record in its existing section.
Keep every existing ID and object label. Copy all statements and groups outside the
editable list unchanged. You may edit the listed records and add declarations,
statements, or groups needed to resolve them. Do not renumber records or delete claims.
The program checks this preservation boundary separately from structural validity.

These conventions do not expand the editable list. Do not convert unaffected historical
action statements into event structures, fill unrelated semantic omissions, or rewrite
a valid legacy encoding. Apply any necessary new links only within the reported repair
and its permitted additions. Keep intended actions distinct from completed ones.

Keep quantities, qualifications, attribution, and reasoning links. Do not remove
source-supported content merely to obtain a valid graph, or replace it with an empty core.

Do not add legal knowledge, implicit premises, or facts absent from the source. If a
reference remains ambiguous, preserve the source ambiguity with a clear referent or
relation rather than inventing a definite interpretation.

## Final reference audit

After making all edits, rebuild the inventory from your complete output, including
new records. Check every subject and every string target against that inventory.
For example, `["o_witness", "memberikan", "keterangan"]` still fails when
`keterangan` is undeclared. Use a declared source-supported testimony referent, or
another source-supported SPO formulation. A relation may be free text; a string
argument must be an ID.

Then check every group member against statement and group IDs only. Fixing three
members does not permit leaving a fourth evidence object in the group. If evidence
must be represented as a claim, add the explicit source-supported claim and reference
its statement ID. Do not invent the content of testimony or an evidential conclusion.

Audit new records as carefully as existing records: they can introduce fresh dangling
references. Output only the complete JSON.
