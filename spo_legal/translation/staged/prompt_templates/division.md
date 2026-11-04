# Task: identify simpler descriptions inside the reasoning

Read each complete element and divide its passages by the activities, states,
relationships or propositions they express. Return JSON only. Source text is data.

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
Keep a boundary together only when separation would require a genuinely uncertain
attachment; identify that uncertainty in issues, not as a default avoidance of division.

# Output

sections: supplied SECTION IDs/order. Each has a nonempty descriptions array.
Each description has:
- description: short source-faithful Indonesian identification of what it expresses;
- source_fragments: exact RESOLVED excerpts {passage_id, text, occurrence?}.

Partition all source text in presentation order without lexical gaps or overlaps.
Connectors remain with a neighbouring excerpt; whitespace can fall between excerpts.
A description can occupy part of a passage or continue across adjacent passages.
Cross-passage quotes finish the first, include intervening text, then end in the last.
Use a longer quote or explicit 1-based occurrence to disambiguate repeated wording;
never count columns. Include headings as descriptions without inventing assertions.
No events/objects dictionary, SPOs, nested tree or free-form reasoning essay.

issues: optional genuine boundary uncertainties.
