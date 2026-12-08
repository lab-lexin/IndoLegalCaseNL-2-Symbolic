"""Completeness/support per condition for SubQ Snap 1.3 next to Decider v14.3.
Same scoring as analysis/results_report.py: pass 1, partial 0.5, fail 0, pooled over a
decision's units (every passage, title lines included), averaged over decisions.
"acc" = decisions with a judged SR; "all100" = all 100 decisions, no judged SR = 0.
Run from the repo root."""
import json, random
from collections import Counter
from pathlib import Path

EV, SQ = Path("runs/evaluation"), Path("work/judge_subq")
CONDS = [
 ("Q9-a0", "rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_01", "rq2-q9b-a0"),
 ("Q9-a1", "rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_02", "rq2-q9b-a1"),
 ("Q9-a2", "rq2-q9b-realigned-a2fix-test100-001_qwen35_9b_01", "rq2-q9b-a2fix"),
 ("Q9-a3", "rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_04", "rq2-q9b-a3"),
 ("Q9-b1", "rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_01", "rq2-q9b-b1"),
 ("Q9-c1", "rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_02", "rq2-q9b-c1"),
 ("Q4-a3", "rq2-slm3-realigned-a3-test100-001_qwen35_4b_01", "rq2-q4b-a3"),
 ("G4-a3", "rq2-slm3-realigned-a3-test100-001_gemma4_e4b_01", "rq2-gemma4-e4b-a3"),
 ("SL-a3", "rq2-slm3-realigned-a3-test100-001_sea_lion45_e2b_01", "rq2-sealion-e2b-a3"),
 ("Q9FT-a1-zs", "rq3-final-w1-zs-e20-test100-001_qwen35_9b_final_w1_zs_e20_01", "rq3-final-w1-zs"),
 ("Q9FT-a1-fs", "rq3-final-w1-fs-e15-test100-001_qwen35_9b_final_w1_fs_e15_01", "rq3-final-w1-fs"),
 ("Q9FT-a0-zs", "rq3-final-w0-zs-e05-test100-001_qwen35_9b_final_w0_zs_e05_01", "rq3-final-w0-zs"),
 ("Q9FT-a0-fs", "rq3-final-w0-fs-e15-test100-001_qwen35_9b_final_w0_fs_e15_01", "rq3-final-w0-fs"),
]
JUDGES = {"subq": lambda p: SQ / f"{p}-test100-subq-snap13", "decider": lambda p: EV / f"{p}-test100-decider-v14-3"}


def w(c):
    n = sum(c.values()); return (c["pass"] + .5 * c["partial"]) / n if n else None


def boot(xs, B=2000, seed=7):
    r = random.Random(seed); n = len(xs); ms = sorted(sum(r.choice(xs) for _ in range(n)) / n for _ in range(B))
    return ms[int(.025 * B)], ms[int(.975 * B) - 1]


def per_decision(run):
    f = run / "evaluation_records.json"
    if not f.is_file(): return None
    out = {}
    for c in json.load(open(f, encoding="utf8"))["cases"]:
        if c["status"] != "completed": continue
        src, cand = Counter(), Counter()
        for e in c["elements"]:
            u = e.get("unit_summary") or {}
            src.update((u.get("source") or {}).get("counts", {})); cand.update((u.get("candidate") or {}).get("counts", {}))
        out[c["evaluation_id"]] = (w(src), w(cand))
    return out


P, IDS = {}, {}
print(f"{'condition':11s} {'judge':8s} {'n':>3s} | {'acc C':>6s} {'acc S':>6s} | {'all100 C':>18s} {'all100 S':>18s}")
for code, tr, pre in CONDS:
    ids = IDS[code] = [c["packet_id"] for c in json.load(open(EV / tr / "summary.json", encoding="utf8"))["cases"]]
    for j, path in JUDGES.items():
        p = per_decision(path(pre))
        if p is None: print(f"{code:11s} {j:8s} missing"); continue
        P[(code, j)] = p
        ac = [v[0] for v in p.values() if v[0] is not None]; as_ = [v[1] for v in p.values() if v[1] is not None]
        c100 = [((p.get(i) or (0, 0))[0] or 0) for i in ids]; s100 = [((p.get(i) or (0, 0))[1] or 0) for i in ids]
        bc, bs = boot(c100), boot(s100)
        print(f"{code:11s} {j:8s} {len(p):3d} | {sum(ac)/len(ac):6.3f} {sum(as_)/len(as_):6.3f} | "
              f"{sum(c100)/len(ids):.3f} [{bc[0]:.2f},{bc[1]:.2f}] {sum(s100)/len(ids):.3f} [{bs[0]:.2f},{bs[1]:.2f}]")
for j in JUDGES:
    base = P.get(("Q9-a3", j))
    if not base: continue
    print(f"\npaired vs Q9-a3, {j} (decisions judged in both): dC [CI]  dS [CI]")
    for code, *_ in CONDS:
        if code == "Q9-a3" or (code, j) not in P: continue
        p = P[(code, j)]; com = [i for i in p if i in base and None not in p[i] + base[i]]
        dc = [p[i][0] - base[i][0] for i in com]; ds = [p[i][1] - base[i][1] for i in com]
        bc, bs = boot(dc), boot(ds)
        print(f"  {code:11s} n={len(com):3d}  dC {sum(dc)/len(dc):+.3f} [{bc[0]:+.3f},{bc[1]:+.3f}]  dS {sum(ds)/len(ds):+.3f} [{bs[0]:+.3f},{bs[1]:+.3f}]")
print("\nSubQ minus Decider on the same decisions: dC  dS")
for code, *_ in CONDS:
    a, b = P.get((code, "subq")), P.get((code, "decider"))
    if not a or not b: continue
    com = [i for i in a if i in b and None not in a[i] + b[i]]
    print(f"  {code:11s} n={len(com):3d} dC {sum(a[i][0]-b[i][0] for i in com)/len(com):+.3f}  dS {sum(a[i][1]-b[i][1] for i in com)/len(com):+.3f}")
