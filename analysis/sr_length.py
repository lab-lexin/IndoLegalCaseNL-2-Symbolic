"""Length of predicates and object descriptions in the saved final SRs (reads saved JSON only).
Word count: split on spaces and underscores.

  python -B -X utf8 analysis/sr_length.py [runs folder, default runs/evaluation]
"""
import json, os, sys, glob, re, statistics as st
from pathlib import Path
os.chdir(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'runs/evaluation')
RUNS = {
    'Q4-a3': 'rq2-slm3-realigned-a3-test100-001_qwen35_4b_01',
    'Q9-a3': 'rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_04',
    'G4-a3': 'rq2-slm3-realigned-a3-test100-001_gemma4_e4b_01',
    'G2-a3': 'extra-g2-a3-test100-001_gemma4_e2b_01',
    'SL-a3': 'rq2-slm3-realigned-a3-test100-001_sea_lion45_e2b_01',
    'Q9-a0': 'rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_01',
    'Q9-a1': 'rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_02',
    'Q9-a2': 'rq2-q9b-realigned-a2fix-test100-001_qwen35_9b_01',
    'Q9-b1': 'rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_01',
    'Q9-c1': 'rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_02',
}
def words(s):
    return len([w for w in re.split(r'[\s_]+', str(s)) if w])
def pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(q * len(xs)))]
print(f"{'cond':6} {'SRs':>4} {'stmts':>6} {'st/dec':>6} | {'pred med':>8} {'p90':>4} {'>=4w%':>6} | {'obj med':>7} {'p90':>4} {'>=10w%':>7} {'list%':>6}")
examples = {}
for k, run in RUNS.items():
    files = glob.glob(run + '/cases/*/*/05_final/representation.json')
    preds, objs, nst, lists = [], [], 0, 0
    for f in files:
        d = json.load(open(f, encoding='utf-8'))
        for oid, desc in (d.get('objects') or {}).items():
            n = words(desc); objs.append(n)
            if re.search(r',| dan | serta ', str(desc)):
                lists += 1
            if n >= 15:
                examples.setdefault(k, []).append(desc)
        for sec in d.get('sections') or []:
            for s in sec.get('statements') or []:
                spo = s.get('spo') or []
                if len(spo) == 3 and spo[1]:
                    preds.append(words(spo[1])); nst += 1
                    if words(spo[1]) >= 6:
                        examples.setdefault(k + ' pred', []).append(spo[1])
    if not files:
        print(k, 'no SRs'); continue
    print(f"{k:6} {len(files):4} {nst:6} {nst/len(files):6.0f} | {st.median(preds):8.0f} {pct(preds,.9):4} "
          f"{100*sum(p>=4 for p in preds)/len(preds):6.1f} | {st.median(objs):7.0f} {pct(objs,.9):4} "
          f"{100*sum(o>=10 for o in objs)/len(objs):7.1f} {100*lists/len(objs):6.1f}")
print()
for k, v in examples.items():
    print(k, len(v), '|', ' || '.join(x[:140] for x in v[:3]))
