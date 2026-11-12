# Response: final SPO representation

Return exactly objects and sections at the root. Construct the final statements
and logical groups in this response.

objects: one complete dictionary of semantic IDs to concise, nonblank Indonesian
labels. Every string SPO argument must resolve to an object, statement or group ID;
a string argument is never a free literal. Preserve written literal forms in
declared objects. A JSON number is allowed when its exact meaning is preserved.

sections: preserve every supplied section ID, heading and order exactly. Each has
exactly id, heading, statements and groups. Statements/groups belong to the section
whose content they express. Either array may be empty for organizational content.

A statement has exactly id and spo: [subject_id, predicate, target].
Use globally unique statement IDs such as s_000001. The subject is a declared object,
statement or group ID. The predicate is a nonblank source-supported relationship.
The target is a declared ID, a JSON number, or actual JSON null for a genuinely
unary predicate. Never use the string null or erase a meaningful target to close IDs.

Event/state properties refer to the same occurrence object. Statement references
are for expressed claims, attribution, assessments and stated grounds; do not use
a statement ID to append circumstances of the action it describes.

A group has exactly id, operator and members. Use unique group IDs such as g_000001.
The only operators are AND and OR; members are statement/group IDs, never objects.
Participant conjunctions require complete connecting statements before grouping.
For complex OR alternatives, bundle all properties of each alternative together
with AND, then put those alternative bundles under OR. Preserve intended scope.
Section membership, shared objects or adjacent statements alone do not imply a group.

Object, statement, group and section IDs must not collide. Forward and cross-section
references are allowed where supported, provided they resolve without statement/group
dependency cycles. Keep source meanings and connections; do not invent if-then rules.

Return only this final JSON. No issues field, intermediate inventories, descriptions,
trees, rewritten passages, Markdown fences or additional fields.
