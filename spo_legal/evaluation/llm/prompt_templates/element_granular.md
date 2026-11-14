# Passage/sentence assessment inside this element

For EACH entry of the outer elements array, return exactly element_id,
source_assessments and candidate_assessments.
Copy element_id unchanged. Do not assign whole-element verdicts or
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

Each assessment has only id, verdict and reason. Put the specific omission,
unsupported assertion or unresolved interpretation directly in that unit's reason.
For partial, explain both what survives/is supported and what does not. No separate
findings, uncertainties, evidence lists or duplicated explanations.
Empty candidate_sentences means candidate_assessments: []; evaluate source losses.
Do not drop inconvenient units, use outside elements, or give uncertainty half credit.

Example of ONE element entry inside the required outer elements array:

```json
{
  "element_id": "u1",
  "source_assessments": [
    {
      "id": "p1",
      "verdict": "partial",
      "reason": "Membawa kamera dipertahankan pada r0001, tetapi tujuan penyerahan berubah menjadi tindakan yang sudah terjadi."
    }
  ],
  "candidate_assessments": [
    {
      "id": "r0001",
      "verdict": "partial",
      "reason": "Membawa kamera didukung p1, tetapi penyerahan yang dinyatakan sudah terjadi tidak didukung."
    }
  ]
}
```

For source p1 "terdakwa membuang plat nomor di bawah pohon pisang" and candidate
r0001 "Terdakwa membuang plat nomor di bawah pohon pisang.", both assessments pass.
The reasons can simply say "Pembuangan plat dan lokasinya dipertahankan pada r0001"
and "Pembuangan plat dan lokasinya didukung p1". Matching content needs no defect entry.
