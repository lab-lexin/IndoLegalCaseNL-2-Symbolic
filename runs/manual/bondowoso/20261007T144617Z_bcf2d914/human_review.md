# Manual-draft reconstruction: qualitative inspection

Reviewed 2026-10-07 by the research assistant against the selected normalized XML and the researcher-created development representation. This is a qualitative inspection, not independent gold annotation or proof of equivalence.

The same configured Gemini model completed verbalization on its second attempt: first attempt timed out after 90.093 seconds, second returned HTTP 200 / STOP after 42.235 seconds. The final response contains 518 candidate tokens. The verbalizer did not run a translator or receive the original passage.

Boundary checks confirmed that verbalizer_input.json equals the exact manual core, has only objects/statements/groups, and that none of the full source passage strings appears in the verbalizer prompt. The saved prompt byte hash matches its run metadata. These checks establish the inspected input boundary, not semantic correctness.

| Observation | Source / SPO IDs | Inspection |
|---|---|---|
| Initial lack of control and movement condition are expressed. | p215–p216; definition statements and g_definisi. | The generic requirements remain distinguishable from the actual episode. |
| Economic value is not required. | p217; s012. | The reconstruction preserves the negative requirement; it does not say the coconuts have no economic value. |
| Intended sale and planned purchase of medicine are distinguished. | p220; s043, s047 and related plan statements. | The reconstruction states intention and planned proceeds without asserting that the sale occurred. |
| The coconuts had not yet been sold before arrest. | p220; s050. | The temporal negative is retained. |
| The eight coconuts and six-green/two-red division are expressed. | p218, p221; quantity/subgroup statements. | The important counts survive this reconstruction. |
| The court conclusion and its stated movement basis are expressed. | p221–p222; s073, s075, s076, g_alasan. | The reconstruction attributes the assessment to the court and gives the recorded physical basis, without introducing a universal legal rule. |
| Wording is awkward in the definition. | First reconstruction paragraph, `penguasanya`. | Readability needs improvement; this is not an exact wording recovery. |
| Witness-name segmentation remains unresolved. | p218; label kesaksian1 and final reconstruction paragraph. | The unpunctuated source sequence was deliberately not resolved in the manual core. Do not treat the reconstructed capitalization as verified identities. |
| Movement is narrated alongside arrest/exhibits. | p220–p221; fourth reconstruction paragraph. | Inspect whether the regrouping implies an unintended temporal association. The source separately presents the court's movement explanation. |

This demonstrates a completed manual-core-to-model-prose path on one development example. It does not establish automatic translation quality: the two separate translator attempts failed before verbalization. It also does not settle the ambiguous barang definition or all possible representation conventions.
