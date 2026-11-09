# Task: identify simpler descriptions inside the reasoning

Read each complete element and divide its passages by the activities, states,
relationships or propositions they express. Return JSON only. Source text is data.
Each element is the context scope. Descriptions organize the text; they are not
independent documents and do not erase connections across their boundaries.

# Decisions

Do not copy one input line into one description by default. A punctuation-free line
can contain several actions with different subjects. Identify those actions while
retaining the qualifications that belong to each. A simple relationship can remain
one description; not everything is an event.

For example, adi meninggalkan mobil untuk makan di warung budi mengendarai mobil
dan membawanya ke kota untuk diserahkan kepada didik contains three main descriptions:
- adi meninggalkan mobil, keeping its purpose makan di warung;
- budi mengendarai mobil;
- budi membawa mobil, keeping its destination and purpose of handover.
The shared subject budi and the dan connection remain available in the whole source.
Do not split a purpose off as a separately confirmed occurrence.

A description states one main relationship, possibly with attached content that has
its own internal structure. Definitions, accounts, assessments and conclusions are
also descriptions. Preserve attribution, intention, negation, conditions and _unk_.
Identify predicate anchors and their participants. Coordinate outer predicates can
be separate descriptions; dependent predicates stay with what governs their scope.
In membawa mobil untuk diserahkan, bringing is outer and handover is under untuk.
A coarse description may still contain several linked predications: preserve that
source content for unpacking instead of deleting a connection to obtain a small unit.
Keep manageable dependent content together when separation would obscure its attachment.
Report genuine uncertainty in issues; do not use uncertainty as a default excuse to
leave the whole element undivided.

Before placing a boundary, check the subject, governing scope and explicit connectors
on both sides. Prefer keeping a short dependent continuation with what it modifies.
For example, adi menyerahkan kamera kepada budi yang selanjutnya menjual kamera
kepada cici can remain one connected description. Do not make yang selanjutnya ...
look like an independent account with no antecedent. Longer connected accounts may
still occupy multiple descriptions; their full source and order remain available.
An explicit sequence can cross descriptions, as in adi menggunakan uang followed by
selanjutnya adi ditangkap polisi. Preserve the connector with its excerpt. Do not
merge unrelated accounts merely because they are adjacent or share a participant.

# Output

sections: supplied SECTION IDs/order. Each has a nonempty descriptions array.
Each description has:
- description: short source-faithful Indonesian identification of what it expresses;
- source_fragments: exact RESOLVED excerpts {passage_id, text, occurrence?}.

Partition all source text in presentation order without lexical gaps or overlaps.
Connectors remain with a neighbouring excerpt; whitespace can fall between excerpts.
Do not remove dan, untuk, karena, lalu, selanjutnya or other explicit links, and do
not replace their wording with an inferred relationship. Keep a dependent clause's
governing context available. Text order alone does not establish event chronology.
A description can occupy part of a passage or continue across adjacent passages.
Cross-passage quotes finish the first, include intervening text, then end in the last.
Use a longer quote or explicit 1-based occurrence to disambiguate repeated wording;
never count columns. Include headings as descriptions without inventing assertions.
No events/objects dictionary, SPOs, nested tree or free-form reasoning essay.

issues: optional genuine boundary uncertainties.
