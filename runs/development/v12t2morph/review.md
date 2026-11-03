# Morph FP8: minimal reference rewriting pilot

2 November 2026. Authorized two-case live translation run, using the existing
Bondowoso/Sukoharjo manifest. No separate tests, prompt-compilation checks, automatic
retry, correction, reconstruction, judge pass or fallback accompanied this run.

## Implementation and frozen settings

- OpenRouter routes the same `deepseek/deepseek-v4.1-flash-1017` model exclusively
  to `morph/fp8`, with `allow_fallbacks: false` and `require_parameters: true`.
  Both completed reference streams report upstream provider Morph.
- Staged v0.12 references returns entity referents and complete minimally rewritten
  passages. The prompt permits supported entity substitutions and necessary suffix
  spacing, preserves other source text, and leaves ambiguous references unchanged
  with an issue. Event/claim contents remain for decomposition.
- The model no longer counts source coordinates or emits edit lists. Code retains
  the source, checks passage membership/order, line breaks and `_unk_` counts, and
  derives `rewrite_audit.json` from source/output differences for inspection.
  The audit neither places replacements nor verifies reference-only changes.
- `model.stage_generation_configs` overrides global generation controls per named
  stage. Saved requests confirm low reasoning for `translation_references` and
  high reasoning for `translation_decomposition`.
- Each call has 65,536 maximum output tokens, temperature 1.0, a 600-second total
  deadline and a 180-second idle timeout. Concurrency is one. Source/prompt code
  stayed frozen after dispatch.

Configuration: [experiment](../../../configs/experiments/staged_v012_morph_rewrite_two_theft.json),
[connection](../../../configs/connections/openrouter_morph_fp8.json),
[low reference reasoning](../../../configs/generation/openrouter_low_reasoning.json).

## Observed stages

| Case / stage | Outcome | Seconds | Input tokens | Output tokens, including reasoning | Reasoning subset | Reported cost, USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Bondowoso / references | Completed; structural checks passed | 210.031 | 6,735 | 29,400 | 24,756 | 0.005981550 |
| Bondowoso / decomposition | Output limit; no final content | 382.422 | 12,391 | 65,536 | 65,536 | 0.013202462 |
| Sukoharjo / references | Completed; structural checks passed | 130.516 | 4,322 | 14,194 | 13,067 | 0.002812324 |
| Sukoharjo / decomposition | Completed; decomposition, assembly and final structural checks passed | 396.125 | 9,330 | 44,714 | 33,612 | 0.008729028 |

Costs and usage are native provider reports. Reasoning is included in output tokens
and must not be added again. Structural acceptance is not semantic acceptance.
Low effort is not a hard reasoning-token budget: both reference calls still produced
substantial reasoning. No independent semantic evaluation was performed.

Terminal batch outcome: one completed case and one failed case; neither was skipped
or left active. Overall status is `failed` because Bondowoso failed, not because
Sukoharjo failed. Total wall time was 1,119.625 seconds (about 18 minutes 40 seconds).
Four calls reported USD 0.030725364 in total; the two reference calls account for
USD 0.008793874. No additional paid retries were dispatched.

Sukoharjo's final SR contains 47 objects, 94 statements, three groups and three
sections. First-pass structural validity does not establish semantic fidelity.

## Concrete inspection of the reference output

Bondowoso: 22 changed passages / 166 aligned difference blocks; two model-reported
ambiguities. Inspect complete source/output passages, because diff blocks can split
one legitimate multiword substitution into misleading fragments.

- p219: `rumahnya` becomes `rumah terdakwa`; `buahnya` becomes
  `buah pohon_kelapa`, retaining the fruit/tree distinction.
- p229: `ia` becomes `terdakwa`, supported by the immediately preceding
  `terdakwa juga mengaku`. However, `di atasnya` remains unresolved.
- p231 explicitly distinguishes trees planted before 1995 from trees planted in
  2005. Reusing one `pohon_kelapa` ID for mentions across these groups risks
  conflating distinct referents. This is not detected by structural validation.
- The model leaves `pohon kelapanya` in p228/p231 and the unclear name sequence
  `muridan alias p niwati mulyadi` unchanged, reporting ambiguity instead of forcing
  a replacement.

Sukoharjo: 10 changed passages / 22 aligned difference blocks; no model-reported
issues. Absence of issues does not establish complete or correct resolution.

- p125: `mesin mobil menyala` becomes
  `mesin mobil_taksi_toyota_avanza menyala`, retaining the engine head.
- p131: `pemiliknya yaitu pt solo sentral taxi` becomes
  `pemilik mobil_taksi_toyota_avanza yaitu pt_solo_sentral_taxi`, keeping the vehicle
  separate from its owner.
- p132: `temannya yang bernama hengki` remains unchanged. Entity-reference
  resolution is therefore incomplete even though validation passed.
- The vehicle's long identifying description is retained in its registry label;
  the requested future vehicle description in p132 remains literal rather than
  being forced into the already identified vehicle ID.

## Concrete inspection of Sukoharjo decomposition

Some inspected distinctions survive: the final graph separates the engine from the
vehicle, retains the purpose link `membawa ... untuk penyerahan ...`, and preserves
the requested vehicle separately from the stolen vehicle. The unresolved `temannya`
is represented later by `[hengki_dpo, teman dari, terdakwa]`; its presence in the
reference text therefore does not by itself prove an end-to-end omission.

One structural pass still hides an attachment problem in ad 2 / p125:

```text
s_terdakwa_mengendarai_mobil_p125:
  [mengendarai_mobil_taksi_toyota_avanza, pelaku, terdakwa]

s_waktu_langsung_p125:
  [s_terdakwa_mengendarai_mobil_p125, langsung pada saat, meninggalkan_mobil_oleh_andi]
```

The timing link targets the actor-property statement rather than the driving event
`mengendarai_mobil_taksi_toyota_avanza`. This differs from attaching time to the event
being described. Both IDs exist, so ordinary reference/schema checks accept it.
This finding needs a convention/prompt review, not an automatic claim that the SR is
faithful. No reconstruction or semantic judge was run to settle the wider output.

## Evidence and interpretation

Original and rewritten text, registry, structural report, derived differences and
transport usage remain together in each case's `02_translation/01_references/`.
Reference audit files explicitly record `meaning_assessed: false` and
`reference_only_changes_verified: false`.

- [Bondowoso references](cases/bondowoso_substantive/20261102T160008Z_c6b8fb76/02_translation/01_references/output.json)
- [Bondowoso rewrite audit](cases/bondowoso_substantive/20261102T160008Z_c6b8fb76/02_translation/01_references/rewrite_audit.json)
- [Bondowoso decomposition limit](cases/bondowoso_substantive/20261102T160008Z_c6b8fb76/02_translation/02_decomposition/transport/progress.json)
- [Sukoharjo references](cases/sukoharjo_substantive/20261102T161001Z_ebc1ed2c/02_translation/01_references/output.json)
- [Sukoharjo final SR](cases/sukoharjo_substantive/20261102T161001Z_ebc1ed2c/05_final/representation.json)
- [Sukoharjo structural report](cases/sukoharjo_substantive/20261102T161001Z_ebc1ed2c/05_final/validation.json)
- [Batch summary](summary.json)

Morph connectivity and the direct-rewrite reference contract worked in this pilot.
Bondowoso did not produce a final SR: high-reasoning decomposition consumed its
entire output allowance before final content. This is a generation-budget failure,
not a coordinate-rendering or schema-validation failure.

If another live check is authorized, a lower decomposition reasoning effort is a
more targeted next variable than another maximum-output increase. This pilot does
not demonstrate that such a change will improve fidelity or complete Bondowoso.

The earlier DeepInfra run used a different reference task and reasoning setting.
Provider, prompt/contract and reference effort changed together here; this pilot
does not isolate their effects or establish a provider speed/quality comparison.
Public route metadata was checked before dispatch using the
[OpenRouter endpoint catalog](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4.1-flash-1017/endpoints)
and [provider routing documentation](https://openrouter.ai/docs/guides/routing/provider-selection).
