# Whole-element judgment allowing partial preservation/support

For EACH entry of the outer elements array, return exactly element_id, completeness,
support and reasons.
Copy element_id unchanged. reasons has exactly completeness and support, with short
Indonesian explanations of the respective verdicts. No separate findings,
uncertainties or evidence lists.

Completeness:
- pass: no explicit source meaning was found missing/changed.
- partial: some substantive meaning is preserved, and some is demonstrably missing
  or changed. The carrying/intended-handover calibration example is partial.
- fail: no substantive source reasoning is preserved, including an empty candidate
  against substantive source reasoning. Not just one missing detail in a long account.
- uncertain: unresolved interpretation prevents choosing the above categories.

Support:
- pass: no unsupported candidate meaning was detected. Empty output asserts nothing.
- partial: the candidate mixes supported and unsupported substantive assertions.
  Carrying followed by an unsupported completed handover is partial, not fully supported.
- fail: none of the candidate's substantive assertions is supported by this source.
- uncertain: unresolved interpretation prevents choosing the above categories.

Partial means a demonstrated mixture, not uncertainty, a small mistake, low confidence
or exactly half the meaning. Explain both what survives/is supported and the specific
defect directly in that dimension's reason. For uncertain, explain the unresolved
interpretation there. The verdict and its reason must agree. No numerical weight
is assigned to partial. Do not return unit assessments.

Example of ONE element entry inside the required outer elements array:

```json
{
  "element_id": "u1",
  "completeness": "partial",
  "support": "partial",
  "reasons": {
    "completeness": "Membawa kamera pada p1 dipertahankan di r0001, tetapi lingkup tujuan penyerahan berubah.",
    "support": "Membawa kamera pada r0001 didukung p1; penyerahan yang dinyatakan sudah terjadi tidak didukung."
  }
}
```
