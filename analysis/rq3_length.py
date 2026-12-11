"""RQ3 checks from saved files (2026-12-08): accepted SRs by decision length (bands as in
ch4_figures.py) and statements per SR of student and baseline on the decisions both accept.

  python -B -X utf8 analysis/rq3_length.py      (reads runs/report/subq/decisions.csv)
"""
import csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'runs/report/subq'    # written by scripts/eval/03_score.py
OUT = ROOT / 'runs/report/analysis'
HERE = REPORT
rows = list(csv.DictReader(open(HERE / 'decisions.csv', encoding='utf-8')))
L = {}
for r in rows:
    if r['judged'] == 'True' and r['C']:
        L[r['packet_id']] = int(r['c_main_pass']) + int(r['c_main_partial']) + int(r['c_main_fail'])
band = lambda p: 0 if L[p] <= 19 else (1 if L[p] <= 28 else 2)
n = [sum(band(p) == b for p in L) for b in range(3)]
print('decisions with a length:', len(L), 'bands', n)
acc = {}
for r in rows:
    if r['outcome'].startswith('succeeded'):
        acc.setdefault(r['condition'], set()).add(r['packet_id'])
for c in ('Q9-a0', 'Q9FT-a0-zs', 'Q9FT-a0-fs', 'Q9-a1', 'Q9FT-a1-zs', 'Q9FT-a1-fs'):
    a = acc.get(c, set())
    print(f"{c:11s} accepted by length (short/medium/long %):",
          ' '.join(f"{100 * sum(band(p) == b for p in a if p in L) / n[b]:.0f}" for b in range(3)))
st = {(r['condition'], r['packet_id']): int(r['statements']) for r in rows if r.get('statements')}
for s, b in (('Q9FT-a0-zs', 'Q9-a0'), ('Q9FT-a0-fs', 'Q9-a0'), ('Q9FT-a1-zs', 'Q9-a1'), ('Q9FT-a1-fs', 'Q9-a1')):
    sh = [p for p in acc[s] & acc[b] if (s, p) in st and (b, p) in st]
    print(f"{s} vs {b}: shared {len(sh)}, statements {sum(st[(s, p)] for p in sh) / len(sh):.1f} vs {sum(st[(b, p)] for p in sh) / len(sh):.1f}")
