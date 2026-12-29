"""Size and form of the accepted SRs (thesis Table 4.3). Reads saved files only: the accepted
SRs (05_final/representation.json) and runs/report/subq/decisions.csv for outcomes, repair
codes and the number of judged source passages. No model calls, no project code.

  python -B -X utf8 analysis/sr_form.py [runs folder, default runs/evaluation]

Writes runs/report/analysis/sr_form.json.

Definitions
  statements/objects/groups  mean per accepted SR
  statements per passage     all statements / all source passages of the same decisions
  linked                     statements whose subject or object is a statement or group id
  long predicate             predicate of 4 or more words (split on spaces and underscores)
  words per statement        words of subject + predicate + object (v30, Table 4.3). A subject or
                             object counts the words of its label in the object dictionary; a
                             link to a statement or group counts as one word; an identifier
                             without a label counts the words of the identifier itself.
  words per predicate        words of the predicate alone
"""
import collections, csv, glob, json, os, re, statistics as st, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'runs/report/subq'    # written by scripts/eval/03_score.py
OUT = ROOT / 'runs/report/analysis'
RUNS = {
    'G4-a3': 'rq2-slm3-realigned-a3-test100-001_gemma4_e4b_01',
    'G2-a3': 'extra-g2-a3-test100-001_gemma4_e2b_01',
    'SL-a3': 'rq2-slm3-realigned-a3-test100-001_sea_lion45_e2b_01',
    'Q4-a3': 'rq2-slm3-realigned-a3-test100-001_qwen35_4b_01',
    'Q9-a3': 'rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_04',
    'Q9-a0': 'rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_01',
    'Q9-a1': 'rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_02',
    'Q9-a2': 'rq2-q9b-realigned-a2fix-test100-001_qwen35_9b_01',
    'Q9-b1': 'rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_01',
    'Q9-c1': 'rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_02',
    # RQ3 chosen checkpoints (2026-12-08)
    'Q9FT-a0-zs': 'rq3-final-w0-zs-e05-test100-001_qwen35_9b_final_w0_zs_e05_01',
    'Q9FT-a0-fs': 'rq3-final-w0-fs-e15-test100-001_qwen35_9b_final_w0_fs_e15_01',
    'Q9FT-a1-zs': 'rq3-final-w1-zs-e20-test100-001_qwen35_9b_final_w1_zs_e20_01',
    'Q9FT-a1-fs': 'rq3-final-w1-fs-e15-test100-001_qwen35_9b_final_w1_fs_e15_01',
}


def words(s):
    return len([w for w in re.split(r'[\s_]+', str(s)) if w])


def main(root):
    rows = collections.defaultdict(dict)
    for r in csv.DictReader(open(REPORT / 'decisions.csv', encoding='utf-8')):
        rows[r['condition']][r['packet_id']] = r
    out = {}
    for k, run in RUNS.items():
        files = glob.glob(os.path.join(root, run, 'cases', '*', '*', '05_final', 'representation.json'))
        S, O, G, P, linked = [], [], [], [], 0
        T, unlabelled = [], 0
        for f in files:
            d = json.load(open(f, encoding='utf-8'))
            secs = d.get('sections') or []
            sts = [s for x in secs for s in x.get('statements') or []]
            grs = [g for x in secs for g in x.get('groups') or []]
            ids = {s['id'] for s in sts} | {g['id'] for g in grs}
            labels = d.get('objects') or {}
            S.append(len(sts)); O.append(len(d.get('objects') or {})); G.append(len(grs))
            for s in sts:
                a, p, b = s['spo']
                P.append(words(p))
                n = words(p)
                for t in (a, b):
                    if isinstance(t, str) and t in ids:
                        n += 1
                    elif isinstance(t, str) and t in labels:
                        n += words(labels[t])
                    else:
                        n += words(t)
                        unlabelled += 1
                T.append(n)
                linked += any(isinstance(t, str) and t in ids for t in (a, b))
        acc = [r for r in rows[k].values() if r['outcome'].startswith('succeeded')]
        assert len(acc) == len(files), (k, len(acc), len(files))
        assert sum(int(r['statements']) for r in acc) == sum(S), k
        passages = sum(int(r[c]) for r in acc for c in ('c_main_pass', 'c_main_partial', 'c_main_fail'))
        codes = collections.Counter(c for r in acc for c in r['repair_codes'].split('|') if c)
        out[k] = dict(
            accepted=len(acc), clean=sum(r['outcome'] == 'succeeded' for r in acc),
            statements=st.mean(S), objects=st.mean(O), groups=st.mean(G),
            statements_total=sum(S), passages=passages, statements_per_passage=sum(S) / passages,
            linked=linked / sum(S), long_predicate=sum(p >= 4 for p in P) / len(P),
            words_per_statement=st.mean(T), words_per_predicate=st.mean(P),
            terms_without_label=unlabelled / (2 * len(T)),
            srs_with_repair=sum(int(r['repair_count']) > 0 for r in acc),
            srs_with_flag=sum(int(r['diagnostic_count']) > 0 for r in acc),
            repair_codes=dict(codes.most_common(4)))
    # the same measures on the decisions shared with Q9-a3
    base = {p for p, r in rows['Q9-a3'].items() if r['outcome'].startswith('succeeded')}
    for k in RUNS:
        sh = [p for p, r in rows[k].items() if r['outcome'].startswith('succeeded') and p in base]
        out[k]['shared_with_Q9-a3'] = dict(
            n=len(sh), statements=st.mean(int(rows[k][p]['statements']) for p in sh),
            statements_Q9a3=st.mean(int(rows['Q9-a3'][p]['statements']) for p in sh))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'sr_form.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items():
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / 'runs/evaluation'))
