# Manual judge review

Checks the reconstruction judge (prompt v7 + Perplexity Decider v1.3) against the
author's own labels. The reconstruction itself is reviewed separately by reading; this
folder only measures agreement on the judge's labels.

## Design

- **Configurations:** a0 (direct SR), a1 (direct trees) and a3 (five-call), all
  Qwen3.5-9B on test100, reconstructed by TokenRouter DeepSeek and judged by the
  Decider (`runs/evaluation/rq2-q9b-{a0,a1,a3}-test100-recon-tokenrouter-decider`).
  Same model, so the judge is tested on three different SR styles: a0 copies the most
  text into long labels, a3 the least, a1 sits in between.
- **Sample:** 20 sections (one decision × one element), each shown as three versions
  A/B/C (a0, a1, a3 in a random order per section). About 300 passage labels and 450
  sentence labels. Drawn with a fixed seed from sections judged in all three runs,
  stratified by element (subject, taking, intent/ownership, aggravating
  circumstances, shared/other), alternating longer and shorter sections, at most one
  section per decision. `pack/sample_record.json` records the details.
- **Why this size:** with Cohen's (1960) large-sample standard error and the judge's
  label mix, about 300 passages give kappa about ±0.1 (95%); 100 would give about
  ±0.16–0.19, too wide to tell "moderate" from "substantial". Support needs more units
  because defects are rare. The draw is prefix-stable, so the sample can be enlarged
  later (`--sections 25`) without losing labels.
- **Blind first:** you label without knowing the configuration or the judge's label.
  After you commit a section, Claude's labels and reasons appear; you keep yours or
  take Claude's. Both your blind and final labels are saved. The judge's label is never
  shown. Reference for all statistics: your blind label.
- **Decision rule (fixed before labelling):** the judge counts as "substantial" if
  pass-vs-not-pass kappa or AC1 is at least 0.61, reported with its interval; and the
  configurations should not differ clearly in "judge minus you".

## Files

| File | What |
|---|---|
| `guidelines.md` | the labelling rules (same meaning as the judge's rules) and the chips |
| `sample.py` | draws the sample into `pack/` |
| `label.html` | the labelling page; open it in a browser from this folder |
| `report.py` | computes the agreement report into `report/` |
| `pack/sections.json`, `sections.js` | what you see: sources and versions A/B/C |
| `pack/key.json` | hidden: configuration per version, judge labels |
| `pack/claude_labels.json`, `.js` | Claude's labels and reasons |
| `pack/sample_record.json` | seed, runs, strata, unit counts |
| `labels/labels.json` | your labels (save from the page and put it here) |
| `report/` | `report.html`, `units.csv`, `disagreements.csv`, `agreement.json` |

Do not open `pack/key.json` or `pack/claude_labels.json` before you have labelled.

## Steps

1. `python -B -X utf8 manual_judge_review/sample.py` (already done; `--force` redraws).
2. Read `guidelines.md`.
3. Open `label.html`. Label a section, commit, look at Claude's labels, keep or take
   them. Progress is kept in the browser; press **Save labels.json** at the end of
   each session and move the file into `labels/` (it overwrites the previous one).
   **Load…** restores it in another browser.
4. `python -B -X utf8 manual_judge_review/report.py` and open `report/report.html`.
