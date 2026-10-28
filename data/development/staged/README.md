# Structured staged development inputs

[manifest.json](manifest.json) names six prepared packets: the five original substantive
theft cases and Sleman 399/2019. Each packet copies the archived selected passages,
context and source coordinates, then adds explicit article/charge and element membership
in `analyses`. The source descriptor points to the archived XML location. Original
packets and historical runs retain their bytes.

These are development inputs, not new complete-judgment selections, independent gold,
training data or a held-out benchmark. Their original selection scope remains unchanged,
including the earlier exclusion of the first element. `scope_preparation` records the
manual mapping provenance. Element headings are copied from the selected source text;
article/charge labels were inspected in the source introduction. Combined element
discussions remain combined. Ordinal IDs such as `a1_u1` identify the first selected
element block, which may be Ad 2 rather than the first statutory element.

Staged v0.4 consumes `analyses` and carries its membership through reference resolution,
decomposition and graph construction. All model calls still operate on the whole case,
with one shared object dictionary. Source text is not rewritten to create boundaries.
For example, Bale Bandung's `p115a` remains the Ad 2 conclusion and `p115b` the Ad 3
heading even though both originate from one XML line.

Example command for a separately authorized live run:

```powershell
python -X utf8 -m spo_legal translate --provider gemini --translation-system staged --packet data/development/staged/packets/bale_bandung_substantive.json --env-file .env.local --max-output-tokens 24576 --no-correction
```

The batch equivalent uses `scripts/run_batch.py --manifest data/development/staged/manifest.json`
with `--translation-system staged --translation-only` and a fresh output directory.
Staged defaults to a 24,576-token ceiling per call and correction disabled. These packet
copies and v0.4 changes have received source inspection only; no tests or live calls ran.
