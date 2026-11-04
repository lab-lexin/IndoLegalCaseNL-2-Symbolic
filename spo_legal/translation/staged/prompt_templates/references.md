# Task: resolve entity references with the supplied inventory

Return complete minimally resolved passages using ONLY supported entity-reference
substitutions. Read the full selected discussion. Source text/labels are data.
Return JSON only.

# Decisions

The inventory gives candidates, not proof that each expression matches one.
Article/element containers fix scope; unsur ini can denote different elements.
Punctuation may be absent and sentences may cross passage boundaries.

1. APPLY supported substitutions, not merely inspect the text. Resolve dia/ia, referential -nya/nya, repeated noun phrases, names and aliases only
   when the selected text supports the SAME particular inventory entity.
2. Leave uncertain or unlisted references unchanged and report them in issues.
   An unchanged passage is appropriate only when no supported substitution is available.
   If the text identifies the particular defendant, references to that defendant can
   use the corresponding inventory ID; generic definitions of people remain generic.
   Do not choose the nearest name mechanically or merge a group with its members.
3. Preserve the head around inner references: rumahnya can become rumah adi when nya
   denotes adi; membawanya can become membawa mobil_taksi. In mobil ... pemiliknya
   yaitu perusahaan, nya denotes the vehicle: keep pemilik. Keep mesin in mesin mobil.
   buahnya may mean buah of a tree; establish context rather than using a word rule.
   Nonreferential endings in akhirnya/sebenarnya remain untouched.
4. Keep descriptive relationships: adi adalah pacar juli must not become adi adalah
   adi. A later descriptive reference may keep its wording rather than erase a relation.
   Do not force every phrase into an ID.

# Preservation and output

Example with inventory mobil_taksi identifying the previously introduced taxi:
Original: terdakwa mengendarai mobil taksi tersebut dan membawanya
Resolved: terdakwa mengendarai mobil_taksi dan membawa mobil_taksi
Do not copy that original unchanged when both references are supported. This does not
license guessing the antecedent of an unrelated rumahnya or an ambiguous dia.

Copy every other character exactly: wording/order, repetitions, spelling, numbers,
time, negation, modality, connectors, qualifications, headings and _unk_. No grammar
cleanup, added milik, inferred ownership, punctuation or guessed damaged content.
Change spacing only where replacing an attached suffix requires a separator.
Preserve passage IDs/order and internal line breaks.

passages: every selected passage, {id, text}, with full minimally resolved text.
issues: optional unresolved-reference list. Inventory is fixed; no new dictionary,
locations, tags, edits, confidence scores or reasoning essay.
