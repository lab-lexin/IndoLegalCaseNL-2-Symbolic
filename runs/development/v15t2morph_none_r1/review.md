# Staged v0.15 live attempt

4 November 2026. Authorized translation-only run with Bondowoso and Sukoharjo selected.
DeepSeek V4.1 Flash 1017 through OpenRouter/Morph FP8; reasoning none, temperature 1,
65,536 maximum output tokens, correction/reconstruction off, concurrency one.
No code or prompts changed during the run. No separate automated tests or judge ran.

## Result and evidence limits

Bondowoso completed inventory, reference resolution and division. During unpacking,
Morph returned code 502: "regional pod proxy response stream failed: error decoding
response body". The saved request state is uncertain, with no finish reason or final
usage. The batch stopped with unconfirmed_request_termination, even though ordinary
stop_on_failure is false. Sukoharjo is not_run. No further requests were dispatched.
No complete unpacking JSON, unpacking validation, encoding or final SR exists.
Do not classify this interruption as a tree-validator rejection.

The batch lasted 612.453 seconds. Four model requests were attempted. Three completed
calls reported 21,039 input and 14,084 output tokens, zero reasoning tokens, and
USD 0.005172825 cost. The fourth request has unreported usage/cost; these are incomplete
totals, not the full billed cost.

## Completed stages

- Inventory: flat ID-to-label dictionary accepted structurally. It retains both
  terdakwa and achmad_ali despite labeling achmad_ali as the named defendant.
- References: 26 passages changed, 164 aligned diff blocks. In p219, buahnya becomes
  buah kelapa; rumahnya remains unresolved. In p220, neneknya becomes nenek_terdakwa.
  p229 still retains ia. Some replacements use newly spelled IDs absent from the
  inventory (jana_alias_b_samsud), requiring later review/declaration.
- Division: 57 descriptions, distributed 7/13/37 across the three elements.
  p219 separates taking/climbing/dropping from transporting the fruit.
  p220 separates the instruction/intended sale/medicine purchase from arrest before sale.
  Exact-source partition/coverage passed; this does not certify boundary meaning.

## Inspection of partial unpacking only

transport/response.partial.txt under 04_unpacking is incomplete and unvalidated.
Visible examples already show points to revisit:

- d_a1_u2_7 makes cara_mengambil_buah_kelapa the subject of mempanjat and kemudian
  mengambil. The actor property names terdakwa, but the action links still risk
  making a method perform the actions.
- d_a1_u2_9 nests selling and buying medicine under an intention link, which preserves
  the intended scope better than independently asserting a completed sale. However,
  the sale's item and purchase's object remain largely embedded in node names.
  Its yaitu edge also attaches the grandmother's identity to the taking event.
- d_a1_u2_13 uses unsur_2_terpenuhi as a node name and only expresses secara ->
  sah dan meyakinkan. The fulfilled conclusion is embedded in the identifier rather
  than an explicit relation to the element.
- d_a1_u1_7 includes bare target "secara sah dan meyakinkan". This violates the readable
  ID convention for string targets; a literal value wrapper or declared readable ID
  would be needed. This is source inspection, not an emitted validation failure.

The updated declaration boundary and literal allocation were not exercised end to end.

## Initial launch and retry

runs/development/v15t2morph_none retains the initial two local failures, zero model
calls: FileNotFoundError while creating deep Windows artifact paths. retry_config.json
there records the extended Windows output path and distinct experiment ID used here.
No failed outputs were overwritten. This was a local-path retry before any paid call,
not an automatic retry of the interrupted provider request.
