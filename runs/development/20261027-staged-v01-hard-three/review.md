# First staged v0.1 run: three difficult development cases

All three attempts stopped at referent resolution. No resolved passage, decomposition,
graph, or final SR was accepted or saved. The three requests returned HTTP 200 with
normal STOP; these were reference-output failures, not transport or truncation failures.
The user authorized three cases and source/result inspection. No code/prompt fixes,
reruns, automated tests, reconstruction, correction, or independent judge were performed.

## Selection and comparison boundary

The retained [selection manifest](selection_manifest.json) preserves the complete substantive
packets. Selected-input JSON bytes match each corresponding retained direct run exactly;
see [comparison.json](comparison.json). Passage presentation and prompts differ by design.

| Case | Selection reason | Direct baseline |
| --- | --- | --- |
| Bondowoso 170/Pid.B/2012 | 30 passages, 13,052 characters; definitions, nested purposes, family/ownership arguments, explicit stop decision | Direct v0.10, 26 October: structurally accepted after a repair that changed meaning |
| Bale Bandung 891/Pid.B/2017 | Five passages, 1,526 characters; evidence/claim grouping, inline element boundaries and conflicting location wording; previous cycle rejection | Direct v0.10, 26 October: rejected after correction introduced cycles |
| Sleman 399/Pid.B/2019 | 46 passages, 18,463 characters; long fraud/participation/concurrence discussion with multiple defendants, customers, conditional bonuses and payments | Direct v0.8, 22 October: structurally accepted after repair, with major coverage omissions |

All used gemini-3.5-flash-lite, temperature 1.0, few-shot prompting and schema output.
The staged attempt explicitly disabled correction and continued the batch after a failed
case, while skipping dependent stages within that case. Earlier direct runs allowed
correction. Sleman's baseline is older. This is diagnostic development evidence, not a
controlled quality benchmark or a causal estimate of staging's effect.

The ordinary invocation was:

```powershell
python -u -B -X utf8 scripts/run_batch.py --manifest runs/development/selections/20261027-staged-v01-hard-three.json --provider gemini --translation-system staged --env-file .env.local --translator-model gemini-3.5-flash-lite --translation-only --temperature 1.0 --prompt-style few-shot --no-correction --reference-corrections 0 --no-stop-on-failure --output-dir runs/development/20261027-staged-v01-hard-three
```

## Outcomes and usage

| Case | Objects / replacement instructions | Saved first validation failure | Calls | Tokens |
| --- | ---: | --- | ---: | ---: |
| Bondowoso | 11 / 83 | overlapping_substitutions | 1 | 11,122 |
| Bale Bandung | 19 / 36 | source_quote_not_found, resolutions[34] | 1 | 5,961 |
| Sleman | 16 / 99 | source_quote_not_found, resolutions[74] | 1 | 14,121 |

Total: three calls and three HTTP attempts, 15,201 input tokens + 16,003 output tokens
= 31,204 reported tokens. Cached-input and thinking counters are unknown, not zero.
The batch took about 32.5 seconds (03:56:08.503–03:56:41.030 UTC). Each reference stage
failed; decomposition and graph statuses are not_run. All three cases were attempted.

These tokens cover only failed first stages. They cannot establish a cheaper complete
pipeline. Earlier complete direct attempts consumed 35,702, 16,129 and 29,853 tokens
respectively, including repairs; their initial-generation totals were 16,850, 10,072
and 14,093. No staged final SR exists for a semantic comparison.

## Bondowoso: overlapping anchors and additional meaning risks

Read the [reference response](bondowoso_substantive/20261027T035608Z_3e1d339e/02_translation/01_references/output.json)
and [saved validation](bondowoso_substantive/20261027T035608Z_3e1d339e/02_translation/01_references/validation.json).

In source p221, the model selected both `buah kelapa` (resolution 17, offsets 113–124)
and its contained `buah` (resolution 19, offsets 113–117). Both target o_kelapa.
It also selected `buah buah kelapa itu` and an inner `buah kelapa` occurrence, and
`achmad ali terdakwa` plus its inner `terdakwa` in p233. Applying these together is
undefined, so code rejected the whole handoff without partially rewriting the passage.

Read-only artifact inspection also found risks beyond the saved first error:

- Resolution 44 selects source_text `ia`, occurrence 1, in p229. Code's literal substring
  matching locates the `ia` inside `alias`: `jana al[ia]s b samsud`. The intended standalone
  pronoun is later in `terdakwa juga mengaku bahwa ia mengambil`. This is an interface
  weakness: an exact substring can exist without being the intended mention. The
  current validator would accept that anchor alone. No corrupted rewritten text was saved.
- Resolution 1 replaces the entire `8 delapan buah kelapa` with o_kelapa, whose description
  is only `buah kelapa`. If applied, that edit would lose the expressed quantity eight.
- Resolution 6 resolves `buahnya` in p219 to o_kelapa. Source says `memanjat pohon kelapa
  kemudian mengambil buahnya`; the suffix points to the tree whose fruit is taken.
  Replacing it with o_kelapa would produce `buah o_kelapa`, changing the attachment.
- Several pohonnya resolutions target the tree itself, requiring review of which thing
  the suffix relates to. Exact anchoring cannot establish semantic correctness.

The earlier direct v0.10 SR reached final structural acceptance but repaired time to
the taking event itself, price to the field itself, and a stepmother relation to the
defendant. Those errors have not been shown fixed: staged execution never reached a graph.

## Bale Bandung: nonexistent occurrence and unresolved element identity

Read the [reference response](bale_bandung_substantive/20261027T035620Z_8cb93250/02_translation/01_references/output.json)
and [saved validation](bale_bandung_substantive/20261027T035620Z_8cb93250/02_translation/01_references/validation.json).

Resolution 34 requests the third occurrence of `saksi dini hariyani` in p116, but the
source contains only two. There is no exact match, so the stage stops.

The response also selects `keterangan terdakwa` and the inner `terdakwa`, occurrence 1,
in both p114 and p116. The later actor mention is a different occurrence. Removing only
the nonexistent-name instruction would therefore still leave overlapping substitutions.

The heading uses o_unsur_2, but its conclusion's `unsur ini` gets a new o_unsur_ini_p115a.
Likewise o_unsur_3 and o_unsur_ini_p116 are separate, without an identity link. That misses
the intended coreference reuse before any graph is built.

One limited positive observation: the candidate object dictionary preserves p114's
`desa ciranjang` and p116's `desa cihanjuang` as separate descriptions. Earlier direct
graphs silently collapsed them. This is a candidate-reference improvement, not a
successful final representation, and the previous group-cycle issue remains untested.

## Sleman: nonexistent occurrence in the long repeated-name passage

Read the [reference response](sleman_399_2019_substantive/20261027T035626Z_97e4f159/02_translation/01_references/output.json)
and [saved validation](sleman_399_2019_substantive/20261027T035626Z_97e4f159/02_translation/01_references/validation.json).

Resolution 74 requests occurrence 6 of `saksi dian novita sari` in p601. There are five.
This stops reference resolution before decomposition can address the earlier omissions.

Additional overlap proposals include `perusahaan power tech` with its inner `power tech`
in p573, and `terdakwa rode arni sinaga` with its inner `terdakwa` in p594. The latter
inner mention is assigned to the collective defendant object, while the full mention
targets an individual defendant: these cannot be applied together.

The direct v0.8 graph omitted much of p574–p582 and p593–p605, including promised royalties,
conditions, individual payments and non-receipt, despite normal STOP below its output cap.
The new attempt also ended normally (7,338 output tokens, 8,192 configured limit), but
did not reach decomposition. It does not demonstrate recovery of any of those meanings.

## Implication for the next discussion

The first observable bottleneck is the stage-1 output/anchoring contract. The model must
enumerate many occurrence-specific edits, avoid nested overlaps, and agree with code
on what counts as a mention. First-stage output alone used 16,003 tokens. Literal substring
matching also permits a wrong mention inside a word. Independently, correct anchoring
would not fix wrong antecedents or quantity loss.

Keep the failed gate and original evidence. Discuss simplifying reference selection and
the rewrite contract before another run; do not merely skip bad entries or relax checks.
No conclusion about staged decomposition/graph quality is available from this batch.

[inspection.json](inspection.json) records additional read-only anchor/overlap findings;
these are separate from the original saved first-error validation reports. Manual source
inspection is not independent gold or an LLM-judge evaluation.
