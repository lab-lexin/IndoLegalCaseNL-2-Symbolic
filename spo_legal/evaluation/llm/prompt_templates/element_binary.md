# Binary judgment for this element

For EACH entry of the outer elements array, return exactly element_id, completeness,
support and reasons.
Copy element_id unchanged. reasons has exactly completeness and support, with short
Indonesian explanations of the respective verdicts. No separate findings,
uncertainties or evidence lists.

For each dimension:
- fail: at least one definite defect was detected. Identify it in that dimension's reason.
- uncertain: no definite defect was established, but a material unresolved
  interpretation prevents deciding. Explain it in that dimension's reason.
- pass: neither a defect nor material uncertainty was detected. This is not proof
  that all meaning was exhaustively verified.

A definite defect takes priority over uncertainty elsewhere in that dimension.
Do not return partial, unit assessments or
numerical scores. All passages and sentences must be considered, but the verdict
is at element level.

An empty candidate against substantive reasoning fails completeness. Its lack of
assertions alone does not fail support. A heading-only source does not justify
inventing a required factual account.

Example of ONE element entry inside the required outer elements array:

```json
{
  "element_id": "u1",
  "completeness": "fail",
  "support": "fail",
  "reasons": {
    "completeness": "Tujuan penyerahan pada p1 berubah menjadi tindakan yang sudah terjadi di r0001.",
    "support": "Penyerahan yang dinyatakan terjadi pada r0001 tidak didukung p1."
  }
}
```
