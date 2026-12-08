# Manual judge review

Checks the reconstruction judge against the author's own labels, with Claude's labels
as a second annotator. The sample was first judged by Jev with prompt v10 (the version
used for the full runs). The judge kept from 8 December is the Perplexity Decider with
prompt v14.3 (the rules in `guidelines.md`), run on the same 60 section-versions in
`runs/development/mjr-sample15-decider-v14-3` (configs in `judge_runs/`). The
reconstruction itself is
reviewed separately by reading; this folder only measures agreement on the judge's
labels.

## Design

- **Configurations:** a0 (direct SR), a1 (direct trees), a2fix (staged core) and a3
  (five-call), all Qwen3.5-9B on test100, reconstructed by DeepSeek v4.1 Flash 1017
  (OpenRouter DeepInfra fp8) and judged by Jev v10
  (`runs/evaluation/rq2-q9b-{a0,a1,a2fix,a3}-test100-jev10`).
- **Sample:** 15 sections (one decision × one element), each shown as four versions
  A–D (the four configurations in a random order per section): 316 passage labels
  (44 on title lines) and 442 sentence labels. Drawn with a fixed seed from the 274
  sections judged in all four runs with identical passages, stratified by element
  (subject, taking, intent/ownership, aggravating circumstances, shared/other; 3
  each), alternating longer and shorter sections, at most one section per decision.
  `pack/sample_record.json` records the details.
- **Why this size:** a power calculation from the earlier 20-section pilot (pass-vs-not
  κ 0.74, chance agreement 0.56, design effect 1.29 for units clustered in sections)
  gives about 250 passages to show κ > 0.61, about 14 sections × 4 versions; 15 was
  chosen. The draw is prefix-stable, so `--sections 20 --force` keeps these 15.
- **Title lines:** every passage the translator got is labelled, title lines
  included, as ordinary passages (decided 2 December). The report has one
  completeness scope over every passage.
- **Practice section:** section 1 was labelled before the rules were realigned;
  run the report with `--exclude-section 1`.
- **Blind first:** you label without knowing the configuration or the judge's label.
  When you press "Show Claude's labels" for a section, Claude's labels and reasons
  appear and differences are marked; you can change yours freely (no commit, 7
  December). The labels you had at that first press are kept as your blind labels;
  later changes are your final labels. The judge's label is never shown. Reference for
  all statistics: your blind label.
- **Decision rule (proposed, confirm before labelling):** on pass vs not pass, the
  judge is acceptable if Cohen's κ ≥ 0.61 and sensitivity (defects the judge catches)
  ≥ 0.70, reported with 95% intervals; AC1 and PABAK only as supporting numbers
  (a constant judge already scores high on them). The configurations should not
  differ clearly in "judge minus you".

## Files

| File | What |
|---|---|
| `guidelines.md` | the labelling rules (word for word the judge's current rules, v14.3) and how to use the page |
| `prepare_sample_judge.py` | writes a judge config for the 60 section-versions (`judge_runs/`; only the v14.3 Decider configs are kept) |
| `sample.py` | draws the sample into `pack/` |
| `label.html` | the labelling page; open it in a browser from this folder |
| `merge_claude_labels.py` | merges Claude's batch labels (`pack/claude_work/labels_*.json`) |
| `report.py` | computes the agreement report into `report/` (or `report_claude/`); none is kept now |
| `pack/sections.json`, `sections.js` | what you see: sources and versions A–D |
| `pack/key.json` | hidden: configuration per version, judge labels |
| `pack/claude_labels.json`, `.js` | Claude's labels and reasons (v14 rules; batches in `pack/claude_work/`) |
| `pack/sample_record.json` | seed, runs, strata, unit counts |
| `labels/labels.json` | your labels (save from the page and put it here) |
| `report/` | `report.html`, `units.csv`, `disagreements.csv`, `agreement.json` |
| `report_claude/` | the same with Claude's labels as the reference |
| `pack_heldout/` | sections 16-30 (`sample.py --sections 30 --skip 15 --pack pack_heldout`), Claude-labelled under v14 (`claude_work/`), to check a rule change on sections it was not tuned on; every script takes `--pack pack_heldout` |
| `archive/` | earlier prompts (v10-v14.2), Claude's earlier label rounds (main and held-out v13), earlier judge configs (`judge_runs/`) and reports (`reports/`), the author's 2 December labels under old rules, the 20 × a0/a1/a3 pack (v7 rules) |

Do not open `pack/key.json`, `pack/claude_labels.json` or `report_claude/` before you
have labelled.

## Steps

1. `python -B -X utf8 manual_judge_review/sample.py` (already done; `--force` redraws).
2. Read `guidelines.md`.
3. Open `label.html`. Label a section (completeness, then support, every version), then
   optionally show Claude's labels. Progress is kept in the browser; press **Save
   labels.json** at the end of each session and move the file into `labels/` (it
   overwrites the previous one). **Load…** restores it (older files with commits are
   converted). **Clear** empties the side and version in view; **Start over** empties all.
4. `python -B -X utf8 manual_judge_review/report.py --judge-run all=runs/development/mjr-sample15-decider-v14-3 --exclude-section 1`
   and open `report/report.html`.
