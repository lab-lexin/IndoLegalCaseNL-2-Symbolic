# Passage/sentence assessment inside this element

Return exactly element_id, source_assessments, candidate_assessments, findings and
uncertainties. Copy element_id unchanged. Do not assign whole-element verdicts or
scores: code derives those from your local assessments.

source_assessments must contain exactly one entry for EVERY source passage ID in
the supplied order. Each entry has exactly id, verdict, reason:
- pass: no missing/changed explicit meaning detected for this passage anywhere in
  this element's reconstruction.
- partial: some substantive meaning survives, but a specific part is missing/changed.
- fail: no substantive meaning of this passage survives.
- uncertain: a material unresolved interpretation prevents deciding.
- not_applicable: the entire passage is organizational metadata or a pure heading;
  explain why. A passage mixing a heading with reasoning is NOT not_applicable.

candidate_assessments must contain exactly one entry for EVERY candidate sentence
ID in supplied order, also with id, verdict, reason:
- pass: no unsupported meaning detected in this sentence against the entire source
  reasoning of this element.
- partial: this sentence mixes supported and unsupported substantive assertions.
- fail: none of its substantive assertions is supported.
- uncertain: a material unresolved interpretation prevents deciding.
- not_applicable: entirely organizational formatting without a substantive assertion.

Read other units within THIS element for references and equivalents before judging
each unit. The two-phones calibration example passes even when items are distributed
across sentences. The carrying/claimed-handover example is partial in both directions.
Do not let a supported subclaim excuse another unsupported subclaim in the sentence.

Every partial/fail needs a finding anchored to that passage/sentence ID and its
affected dimension. Every uncertain assessment needs an anchored uncertainty.
An assessment cannot pass/be not_applicable while findings flag that same unit/direction.
Use a short reason per unit; report substantive details in the anchored findings.
Empty candidate_sentences means candidate_assessments: []; evaluate source losses.
Do not drop inconvenient units, use outside elements, or give uncertainty half credit.

For the shared carrying/claimed-handover example with element_id u1:

```json
{"element_id":"u1","source_assessments":[{"id":"p1","verdict":"partial","reason":"Membawa dipertahankan, tetapi tujuan penyerahan berubah."}],"candidate_assessments":[{"id":"r0001","verdict":"partial","reason":"Membawa didukung, tetapi penyerahan yang dinyatakan terjadi tidak didukung."}],"findings":[{"affects":["completeness","support"],"source_ids":["p1"],"candidate_ids":["r0001"],"source_evidence":["untuk diserahkan kepada rani"],"candidate_evidence":["dan menyerahkannya kepada Rani"],"explanation":"Kedua unit memiliki bagian yang sejalan dan perubahan lingkup penyerahan."}],"uncertainties":[]}
```
