"""Chapter 4 counts from the report: outcomes, failure causes, decision length of accepted
and not accepted SRs. Reads runs/report/subq/ (or the folder given). No model calls.

  python -B -X utf8 analysis/ch4_numbers.py [report folder]
"""
import json, csv, sys, statistics as st
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'runs/report/subq'    # written by scripts/eval/03_score.py
OUT = ROOT / 'runs/report/analysis'
R = sys.argv[1] if len(sys.argv) > 1 else str(REPORT)
S = json.load(open(R + '/summary.json', encoding='utf-8'))
for n, c in S['conditions'].items():
    print(n, c['outcomes'], c['failure_categories'])
rows = list(csv.DictReader(open(R + '/decisions.csv', encoding='utf-8')))
print(list(rows[0].keys()))
# passages per decision from the Q9-a3 judged rows (completeness covers every passage)
P = {}
for r in rows:
    if r['condition'] == 'Q9-a3' and r['judged'] == 'True' and r['C']:
        P[r['packet_id']] = int(r['c_main_pass']) + int(r['c_main_partial']) + int(r['c_main_fail'])
print('a3 judged', len(P), 'median passages', st.median(P.values()))
for n in ('G4-a3', 'G2-a3', 'SL-a3', 'Q4-a3', 'Q9-a0', 'Q9-a2'):
    acc = [P[r['packet_id']] for r in rows if r['condition'] == n and r['judged'] == 'True' and r['packet_id'] in P]
    fail = [v for k, v in P.items() if k not in {r['packet_id'] for r in rows if r['condition'] == n and r['judged'] == 'True'}]
    print(n, 'accepted median', st.median(acc), len(acc), 'not accepted median', st.median(fail) if fail else '-', len(fail))
J = {n: {r['packet_id'] for r in rows if r['condition'] == n and r['judged'] == 'True'} for n in ('Q9-a3', 'Q9-b1')}
print('only b1', len(J['Q9-b1'] - J['Q9-a3']), 'only a3', len(J['Q9-a3'] - J['Q9-b1']))
