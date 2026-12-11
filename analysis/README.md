# Thesis numbers and figures

Scripts behind the numbers and figures of Chapters 3 and 4 that the score report does
not already hold. They read saved files only and make no model call. Run them from any
folder after `python scripts/eval/run_all.py` has written `runs/report/subq/`.
`ch4_figures.py` needs matplotlib.

| Script | Reads | Gives | Chapter |
|---|---|---|---|
| `xml_tag_all.py` | Luna's theft batch lists, the XML snapshots | Theft decisions without a `pertimbangan_hukum` tag | 3 |
| `xml_tag_check.py` | The packets, the XML snapshots | Where element discussions sit relative to the XML tags | 3 |
| `teacher_data.py` | `data/sft/theft/cases.csv`, the splits and packets | Teacher outcomes per batch and split, decision sizes by outcome | 3 |
| `ch4_numbers.py` | `runs/report/subq/` | Outcomes, failure causes, decision length of accepted SRs | 4 |
| `sr_form.py` | Final SRs, `runs/report/subq/decisions.csv` | Size and form of the accepted SRs (`runs/report/analysis/sr_form.json`) | 4 |
| `sr_length.py` | Final SRs of RQ1/RQ2 | Predicate and object label lengths | 4 |
| `rq3_numbers.py` | `runs/report/subq/`, the RQ3 validation runs | RQ3 outcomes, paired differences, every candidate checkpoint | 4 |
| `rq3_length.py` | `runs/report/subq/decisions.csv` | RQ3 acceptance by decision length, statements per SR | 4 |
| `ch4_figures.py` | `runs/report/subq/`, `runs/training/*/metrics.jsonl` | The Chapter 4 figures as PDFs in `runs/report/analysis/` | 4 |

The data they need: `python scripts/fetch_data.py data sft translation eval rq3`. The
two XML scripts fall back to the corpus (`configs/data/corpus.json`) for a decision
without a snapshot; all 2,398 have one.

Checked on 11 December 2026: every script prints the same output as the copy used to
write the thesis, `sr_form.json` and the six PDFs are byte-identical (with
`SOURCE_DATE_EPOCH=0`), and `teacher_data.py` gives the thesis counts (train 1,236 clean,
275 with repairs or flags, 145 failed; validation 160, 40, 7).
