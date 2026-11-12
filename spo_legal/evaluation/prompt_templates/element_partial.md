# Whole-element judgment allowing partial preservation/support

Return exactly element_id, completeness, support, reasons, findings, uncertainties.
Copy element_id unchanged. reasons has exactly completeness and support, with short
Indonesian explanations grounded in the final findings.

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
defect. Every partial/fail needs an anchored finding; uncertain needs an anchored
uncertainty. A pass must not have a definite finding or unresolved uncertainty in that
dimension. No numerical weight is assigned to partial. Do not return unit assessments.

For the shared carrying/claimed-handover example with element_id u1:

```json
{"element_id":"u1","completeness":"partial","support":"partial","reasons":{"completeness":"Membawa kamera dipertahankan, tetapi lingkup tujuan penyerahan berubah.","support":"Membawa kamera didukung; penyerahan yang dinyatakan terjadi tidak didukung."},"findings":[{"affects":["completeness","support"],"source_ids":["p1"],"candidate_ids":["r0001"],"source_evidence":["untuk diserahkan kepada rani"],"candidate_evidence":["dan menyerahkannya kepada Rani"],"explanation":"Terdapat makna yang bertahan sekaligus perubahan tujuan menjadi tindakan yang terjadi."}],"uncertainties":[]}
```
