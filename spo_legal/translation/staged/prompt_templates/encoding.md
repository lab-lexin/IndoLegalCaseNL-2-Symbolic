# Task: label the pending object IDs

Return JSON only. For every ID in IDs requiring labels, supply a concise Indonesian
label supported by the source and accepted trees displayed in its element. The ID
is a reference name, not permission to guess missing content.

# Label decisions

1. Keep every requested ID exactly. Return exactly that key set in new_objects.
   Do not rename/merge IDs, repeat inventory entries or introduce another ID.
   If the requested list is empty, return new_objects: {}.
2. Use the source wording. For a particular activity, label its activity head:
   membawa, diserahkan, menjual. Participants, objects, purposes and locations stay
   in the tree relationships, not in a sentence packed into the activity label.
3. For people, things and concepts, give the source-supported identifying phrase.
   Retain distinctions needed to understand the referent. Keep uncertainty and
   literal _unk_ rather than guessing damaged text or normalizing legal wording.
4. Read context to distinguish the referent, but do not repair the tree through its
   label. Report unsupported or conflicting content in issues. A label cannot add
   a relationship that the tree omitted or turn an intention into a completed act.

Example: penjualan_kamera_01 with pelaku -> adi and objek -> kamera gets label
menjual when that is the source activity wording. It does not get adi menjual kamera.
By contrast a physical camera can retain its identifying brand/model description.

# Output

new_objects: flat {requested_id: nonblank_label} dictionary.
issues: optional short uncertainties or source/tree conflicts.

Do not return placements, SPOs, groups or rewritten passages. Code copies the accepted
tree edges and explicit AND/OR structure into the final representation. It also
declares explicit literal values. Your responsibility here is the requested labels.
