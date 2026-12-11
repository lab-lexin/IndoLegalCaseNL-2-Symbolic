"""RQ3 numbers for Chapter 4 from saved files only (2026-12-08): outcomes and failure causes of
the four students on test100, paired differences (from summary.json, main judge), and the
accepted and clean SRs of every candidate checkpoint on validation_100.

  python -B -X utf8 analysis/rq3_numbers.py [runs folder, default runs/evaluation]
"""
import json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'runs/report/subq'    # written by scripts/eval/03_score.py
OUT = ROOT / 'runs/report/analysis'
HERE = REPORT
runs = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'runs/evaluation'
S = json.load(open(HERE / 'summary.json', encoding='utf-8'))
C = S['conditions']
print('judge:', S.get('judge'))
print('\n== outcomes on test100 ==')
for n in ('Q9-a0', 'Q9FT-a0-zs', 'Q9FT-a0-fs', 'Q9-a1', 'Q9FT-a1-zs', 'Q9FT-a1-fs'):
    c = C[n]
    print(f"{n:11s} accepted {c['produced']:3d} clean {c['outcomes'].get('succeeded', 0):3d}"
          f" failed {100 - c['produced']:3d} (final SR {c['outcomes'].get('failed_final_sr', 0)})  causes {c['failure_categories']}")
print('\n== paired vs Q9-a3 (judged in both) ==')
for n, p in S['paired'].items():
    print(f"{n:11s} n {p['n_judged']:3d}  dC {p['C']['judged']:+.3f} [{p['C']['judged_ci'][0]:+.3f}, {p['C']['judged_ci'][1]:+.3f}]"
          f"  dS {p['S']['judged']:+.3f} [{p['S']['judged_ci'][0]:+.3f}, {p['S']['judged_ci'][1]:+.3f}]")
print('\n== RQ3: student vs baseline ==')
for n, p in S['paired_rq3'].items():
    print(f"{n:11s} vs {p['baseline']}  judged n {p['n_judged']:3d}  dC {p['C']['judged']:+.3f} [{p['C']['judged_ci'][0]:+.3f}, {p['C']['judged_ci'][1]:+.3f}]"
          f"  dS {p['S']['judged']:+.3f} [{p['S']['judged_ci'][0]:+.3f}, {p['S']['judged_ci'][1]:+.3f}]"
          f" | all-100 dC {p['C']['all']:+.3f} [{p['C']['all_ci'][0]:+.3f}, {p['C']['all_ci'][1]:+.3f}]"
          f"  dS {p['S']['all']:+.3f} [{p['S']['all_ci'][0]:+.3f}, {p['S']['all_ci'][1]:+.3f}]")
print('\n== candidate checkpoints on validation_100 (accepted / clean) ==')
for w, code in (('w0-zs', 'Q9FT-a0-zs'), ('w0-fs', 'Q9FT-a0-fs'), ('w1-zs', 'Q9FT-a1-zs'), ('w1-fs', 'Q9FT-a1-fs')):
    row = []
    for e in ('e05', 'e10', 'e15', 'e20'):
        d = list(runs.glob(f'rq3-final-{w}-val100-001_*_{e}_01'))
        if not d:
            row.append('--'); continue
        cs = json.load(open(d[0] / 'summary.json', encoding='utf-8'))['cases']
        out = Counter((c.get('translation_report') or {}).get('outcome') or 'failed_no_sr' for c in cs)
        acc = out['succeeded'] + out['succeeded_with_findings']
        row.append(f"{acc}/{out['succeeded']} (n={len(cs)})")
    print(f"{code:11s}", '  '.join(row))
