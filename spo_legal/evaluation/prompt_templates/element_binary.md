# Binary judgment for this element

Return exactly element_id, completeness, support, reasons, findings, uncertainties.
Copy element_id unchanged. reasons has exactly completeness and support, with short
Indonesian explanations grounded in the final findings.

For each dimension:
- fail: at least one definite defect was detected. Include an anchored finding.
- uncertain: no definite defect was established, but a material unresolved
  interpretation prevents deciding. Include an anchored uncertainty.
- pass: neither a defect nor material uncertainty was detected. This is not proof
  that all meaning was exhaustively verified.

A definite defect takes priority over uncertainty elsewhere in that dimension.
Use [] for empty findings/uncertainties. Do not return partial, unit assessments or
numerical scores. All passages and sentences must be considered, but the verdict
is at element level.

An empty candidate against substantive reasoning fails completeness. Its lack of
assertions alone does not fail support. A heading-only source does not justify
inventing a required factual account.

For the shared carrying/claimed-handover example with element_id u1:

```json
{"element_id":"u1","completeness":"fail","support":"fail","reasons":{"completeness":"Lingkup tujuan penyerahan hilang.","support":"Penyerahan dinyatakan terjadi tanpa dukungan sumber."},"findings":[{"affects":["completeness","support"],"source_ids":["p1"],"candidate_ids":["r0001"],"source_evidence":["untuk diserahkan kepada rani"],"candidate_evidence":["dan menyerahkannya kepada Rani"],"explanation":"Membawa tetap dinyatakan, tetapi tujuan penyerahan berubah menjadi tindakan yang terjadi."}],"uncertainties":[]}
```
