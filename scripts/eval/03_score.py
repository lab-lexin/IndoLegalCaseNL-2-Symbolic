"""Step 3: score every condition and write the Chapter 4 results report (no model calls).

  python scripts/eval/03_score.py [condition ...] [--judge subq|decider] [--out FOLDER]

Reads saved runs only, all in runs/evaluation/: per condition of
configs/evaluation/conditions.json its translation run (test100), its reconstruction run
(<prefix>-test100-recon-deepinfra) and its judge run:
  subq     <prefix>-test100-subq-snap13, SubQ Snap 1.3, prompt v14.3: the main judge
           (step 2). Judge tokens come from its answer files; output tokens are 0.
  decider  <prefix>-test100-decider-v14-3, Perplexity Decider v1.3, prompt v14.3: a second
           judge, run earlier with scripts/run_experiment.py; deprecated on 10 December and read
           from deprecated/evaluation_20261210/runs/evaluation/ (Q9-a0..a3 there were judged
           before the SubQ repeat run that the thesis uses).
With condition codes or prefixes (e.g. G2-a3) it scores only those; paired differences need the
other condition of the pair too. Writes into --out (default runs/report/<judge>/, or
runs/report/selected/<judge>/ when conditions are named):

  index.html        the report (open in a browser)
  decisions.csv     one row per condition x decision (outcome, checks, tokens, scores, SR size)
  elements.csv      one row per condition x judged element consideration (label counts, element type)
  stages.csv        translation tokens per condition x stage (accepted attempt)
  summary.json      every number shown in the report

Scores (thesis 3.8.3): pass = 1, partial = 0.5, fail = 0, averaged over the units of a
decision, then over decisions. "All 100": a decision without a judged SR scores 0.
"Judged": only decisions with a judged SR. Completeness covers every passage the translator
got, title lines included (author, 2 Dec). Intervals: 95% percentile bootstrap over
decisions (2,000 resamples, seed 7). Paired differences: every condition against Q9-a3,
and each RQ3 student against its untuned baseline (Q9-a0 or Q9-a1).
"""

from __future__ import annotations

import csv
import html
import json
import random
import re
import statistics as st
import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

from _common import CONDITIONS_FILE, PROJECT_ROOT, RUNS, SETTINGS, judge_id, read_json, recon_id, selected, translation_run

OUT = PROJECT_ROOT / "runs/report"
BOOT = 2000

_SETTINGS = read_json(CONDITIONS_FILE)
# code, research question, model, workflow, translation run (folder name), condition
CONDITIONS = []   # filled in main(): the translation run is resolved there
RQ2, RQ1, RQ3 = (_SETTINGS["groups"][name] for name in ("RQ2", "RQ1", "RQ3"))
RQ3_BASE = _SETTINGS["rq3_baselines"]
BASE = _SETTINGS["baseline"]
JUDGES = {"subq": "SubQ Snap 1.3 (prompt v14.3)", "decider": "Perplexity Decider v1.3 (prompt v14.3)"}
JUDGE = "subq"  # set in main()


def finished_runs(c: dict) -> bool:
    return (translation_run(c) is not None and (RUNS / recon_id(c) / "summary.json").is_file()
            and (judge_dir(RUNS, c) / "evaluation_records.json").is_file())


def resolve_conditions(names: list[str]) -> list[tuple]:
    rows, chosen = [], selected(names)
    missing = [c["code"] for c in chosen if not finished_runs(c)]
    if missing:
        ready = [c["code"] for c in chosen if c["code"] not in missing]
        raise SystemExit(f"not translated, reconstructed and judged yet: {', '.join(missing)}"
                         + (f"\nto score the finished ones: python scripts/eval/03_score.py {' '.join(ready)}" if ready else ""))
    for c in chosen:
        run = translation_run(c)
        rows.append((c["code"], c["rq"], c["model"], c["workflow"], run.name, c))
    return rows


def judge_dir(runs: Path, condition: dict) -> Path:
    if JUDGE == "subq":
        return runs / judge_id(condition)
    # Deprecated on 10 December: the second judge's runs moved with the rest of the old evaluation.
    return PROJECT_ROOT / "deprecated" / "evaluation_20261210" / "runs" / "evaluation" / f"{condition['prefix']}-test100-decider-v14-3"


def answer_usage(folder: Path) -> dict:
    """SubQ: one answer file per element; usage.input_tokens, output always 0."""
    calls = inp = out = 0
    for f in folder.glob("*.json"):
        u = (load(f).get("usage") or {})
        calls += 1; inp += u.get("input_tokens") or 0; out += u.get("output_tokens") or 0
    return {"calls": calls, "input": inp, "output": out, "total": inp + out, "complete": True}


OUTCOMES = [("succeeded", "SR, no findings"), ("succeeded_with_findings", "SR with findings"),
            ("failed_final_sr", "SR failed final check"), ("failed_no_sr", "no SR")]
STRATA = ("subject", "taking", "intent_ownership", "aggravating", "shared_other")
PATTERNS = [
    ("subject", r"barang ?siapa|setiap orang"),
    ("taking", r"mengambil"),
    ("intent_ownership", r"maksud|dimiliki|memiliki|dikuasai|melawan hukum|kepunyaan|milik orang lain"),
    ("aggravating", r"malam|pekarangan|rumah|dua orang atau lebih|bersekutu|bersama|membongkar|merusak"
                    r"|memanjat|anak kunci|perintah palsu|pakaian jabatan|kekerasan|ancaman|ternak"),
]


def stratum(heading, element_id):
    if "shared" in element_id:
        return "shared_other"
    for name, pattern in PATTERNS:
        if re.search(pattern, (heading or "").lower()):
            return name
    return "shared_other"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def tokens(usage):
    t = (usage or {}).get("reported_tokens") or {}
    return {"calls": (usage or {}).get("model_calls") or 0, "input": t.get("input_tokens") or 0,
            "output": t.get("output_tokens") or 0, "total": t.get("total_tokens") or 0,
            "complete": bool((usage or {}).get("usage_complete"))}


def wscore(c):
    n = c.get("pass", 0) + c.get("partial", 0) + c.get("fail", 0)
    return (c.get("pass", 0) + 0.5 * c.get("partial", 0)) / n if n else None


def sscore(c):
    n = c.get("pass", 0) + c.get("partial", 0) + c.get("fail", 0)
    return c.get("pass", 0) / n if n else None


def words(x):
    return len(str(x).replace("_", " ").split())


def sr_structure(path):
    try:
        r = load(path)
    except (OSError, ValueError):
        return {}
    objs = r.get("objects") or {}
    stmts = [x for sec in r.get("sections", []) for x in sec.get("statements", [])]
    slots = [t for x in stmts for t in (x.get("spo") or []) if isinstance(t, str)]
    sizes = [words(objs.get(t, t)) for t in slots]
    return {"statements": len(stmts), "objects": len(objs), "sections": len(r.get("sections", [])),
            "words_per_slot": st.mean(sizes) if sizes else None,
            "long_slot_share": sum(s >= 8 for s in sizes) / len(sizes) if sizes else None}


# ---------- collect ----------

def collect(runs: Path):
    decisions, elements, stages = [], [], defaultdict(lambda: defaultdict(lambda: Counter()))
    run_usage = {}
    for code, rq, model, workflow, tr_id, condition in CONDITIONS:
        tr = runs / tr_id
        rec_id, jdir = recon_id(condition), judge_dir(runs, condition)
        summary = load(tr / "summary.json")
        recon = load(runs / rec_id / "summary.json")
        recon_use = {r["packet_id"]: tokens(r.get("usage")) for r in recon["cases"]}
        judged = {}
        records = load(jdir / "evaluation_records.json")
        for c in records["cases"]:
            if c["status"] == "completed":
                judged[c["evaluation_id"]] = c
        case_judge_use = {}
        if JUDGE != "subq":
            jsum = load(jdir / "summary.json")
            judge_use = tokens(jsum.get("usage_including_abandoned") or jsum.get("usage"))
        else:  # SubQ: sum the answer files
            case_judge_use = {pid: answer_usage(jdir / "answers" / pid) for pid in judged}
            judge_use = {k_: sum(u[k_] for u in case_judge_use.values()) for k_ in ("calls", "input", "output", "total")}
            judge_use["complete"] = True
        run_usage[code] = {"translation": tokens(summary.get("usage")),
                           "reconstruction": tokens(recon.get("usage_including_abandoned") or recon.get("usage")),
                           "judge": judge_use}
        for case in summary["cases"]:
            pid = case["packet_id"]
            rep = case.get("translation_report") or {}
            outcome = rep.get("outcome") or ("failed_no_sr" if case.get("status") != "completed" else "unknown")
            folder = tr / case["run_path"] if case.get("run_path") else None
            use = tokens(case.get("usage"))
            headings = {}
            if folder and (folder / "01_inputs" / "packet.json").is_file():
                packet = load(folder / "01_inputs" / "packet.json")
                headings = {e["id"]: e.get("heading") for a in packet.get("analyses", []) for e in a["elements"]}
            if folder and (folder / "run.json").is_file():
                try:
                    run_stages = (load(folder / "run.json").get("usage") or {}).get("stages") or {}
                except (OSError, ValueError):
                    run_stages = {}
                per_family = defaultdict(Counter)
                for name, u in run_stages.items():
                    family = name.split("__")[0].replace("translation_", "")
                    t = tokens(u)
                    per_family[family].update({"calls": t["calls"], "input": t["input"], "output": t["output"], "total": t["total"]})
                for family, c in per_family.items():
                    stages[code][family].update(c)
                    stages[code][family]["decisions"] += 1
            row = {"condition": code, "rq": rq, "model": model, "workflow": workflow, "packet_id": pid,
                   "outcome": outcome, "failure_category": case.get("failure_category") or "",
                   "repair_count": rep.get("repair_count") or 0, "diagnostic_count": rep.get("diagnostic_count") or 0,
                   "repair_codes": "|".join(rep.get("repair_codes") or []),
                   "diagnostic_codes": "|".join(rep.get("diagnostic_codes") or []),
                   "error_codes": "|".join(rep.get("final_sr_error_codes") or []),
                   "finding_stages": "|".join(dict.fromkeys(s.split("__")[0] for s in rep.get("finding_stages") or [])),
                   "tr_calls": use["calls"], "tr_input": use["input"], "tr_output": use["output"], "tr_total": use["total"],
                   "recon_total": recon_use.get(pid, {}).get("total", 0), "judged": pid in judged}
            if outcome.startswith("succeeded") and folder:
                row.update(sr_structure(folder / "05_final" / "representation.json"))
            jc = judged.get(pid)
            counts = {k: Counter() for k in ("c_main", "s")}
            if jc:
                row["judge_total"] = (case_judge_use[pid]["total"] if pid in case_judge_use
                                      else tokens(jc.get("usage"))["total"])
                for e in jc["elements"]:
                    u = e.get("unit_summary") or {}
                    main = Counter((u.get("source") or {}).get("counts", {}))  # every passage
                    sup = Counter((u.get("candidate") or {}).get("counts", {}))
                    counts["c_main"].update(main); counts["s"].update(sup)
                    elements.append({"condition": code, "packet_id": pid, "element_id": e["element_id"],
                                     "stratum": stratum(headings.get(e["element_id"]), e["element_id"]),
                                     **{f"c_{k}": main.get(k, 0) for k in ("pass", "partial", "fail")},
                                     **{f"s_{k}": sup.get(k, 0) for k in ("pass", "partial", "fail")}})
            for side in counts:
                for k in ("pass", "partial", "fail"):
                    row[f"{side}_{k}"] = counts[side].get(k, 0)
            row["C"] = wscore(counts["c_main"]) if jc else None
            row["S"] = wscore(counts["s"]) if jc else None
            row["C_strict"] = sscore(counts["c_main"]) if jc else None
            row["S_strict"] = sscore(counts["s"]) if jc else None
            decisions.append(row)
    return decisions, elements, stages, run_usage


# ---------- statistics ----------

def boot_mean(xs, seed=7):
    if not xs:
        return None
    rng = random.Random(seed)
    n = len(xs)
    ms = sorted(sum(rng.choice(xs) for _ in range(n)) / n for _ in range(BOOT))
    return [ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT) - 1]]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def analyse(decisions, elements, stages, run_usage):
    by = defaultdict(list)
    for d in decisions:
        by[d["condition"]].append(d)
    res = {"conditions": {}, "paired": {}, "strata": {}, "codes": {}}
    for code, *_ in CONDITIONS:
        ds = by[code]
        n = len(ds)
        produced = [d for d in ds if d["outcome"].startswith("succeeded")]
        judged = [d for d in ds if d["judged"]]
        out = Counter(d["outcome"] for d in ds)
        tr_total = sum(d["tr_total"] for d in ds)
        calls = sum(d["tr_calls"] for d in ds)
        u = run_usage[code]
        entry = {
            "decisions": n, "outcomes": dict(out), "produced": len(produced), "judged": len(judged),
            "failure_categories": dict(Counter(d["failure_category"] for d in ds if d["failure_category"])),
            "repairs_per_sr": mean([d["repair_count"] for d in produced]),
            "diagnostics_per_sr": mean([d["diagnostic_count"] for d in produced]),
            "srs_with_repairs": sum(d["repair_count"] > 0 for d in produced),
            "srs_with_diagnostics": sum(d["diagnostic_count"] > 0 for d in produced),
            "tokens": {
                "translation_total": tr_total, "translation_calls": calls,
                "translation_input": sum(d["tr_input"] for d in ds), "translation_output": sum(d["tr_output"] for d in ds),
                "per_decision": tr_total / n if n else None, "per_call": tr_total / calls if calls else None,
                "calls_per_decision": calls / n if n else None,
                "per_final_sr": tr_total / len(produced) if produced else None,
                "output_per_call": sum(d["tr_output"] for d in ds) / calls if calls else None,
                "reconstruction_total": u["reconstruction"]["total"], "judge_total": u["judge"]["total"],
                "judge_calls": u["judge"]["calls"],
                "reconstruction_per_judged": u["reconstruction"]["total"] / len(judged) if judged else None,
                "judge_per_judged": u["judge"]["total"] / len(judged) if judged else None,
                "usage_complete": {k: v["complete"] for k, v in u.items()},
            },
            "stages": {f: dict(c) for f, c in stages[code].items()},
        }
        for key in ("C", "S", "C_strict", "S_strict"):
            all100 = [d[key] if d[key] is not None else 0.0 for d in ds]
            only = [d[key] for d in ds if d[key] is not None]
            entry[key] = {"all": mean(all100), "all_ci": boot_mean(all100), "judged": mean(only), "judged_ci": boot_mean(only)}
        for side, label in (("c_main", "completeness"), ("s", "support")):
            entry[f"units_{label}"] = {k: sum(d[f"{side}_{k}"] for d in ds) for k in ("pass", "partial", "fail")}
        for key in ("statements", "objects", "words_per_slot", "long_slot_share"):
            entry[key] = mean([d.get(key) for d in produced])
        res["conditions"][code] = entry
    # paired differences against Q9-a3
    base = {d["packet_id"]: d for d in by.get(BASE, [])}
    for code, *_ in CONDITIONS:
        if code == BASE or not base:
            continue
        other = {d["packet_id"]: d for d in by[code]}
        common_all = sorted(set(base) & set(other))
        common_j = [p for p in common_all if base[p]["judged"] and other[p]["judged"]]
        entry = {"n_all": len(common_all), "n_judged": len(common_j)}
        for key in ("C", "S"):
            da = [(other[p][key] or 0.0) - (base[p][key] or 0.0) for p in common_all]
            dj = [other[p][key] - base[p][key] for p in common_j]
            entry[key] = {"all": mean(da), "all_ci": boot_mean(da), "judged": mean(dj), "judged_ci": boot_mean(dj)}
        res["paired"][code] = entry
    # RQ3: each student against its untuned baseline (same workflow), same method
    res["paired_rq3"] = {}
    for code, base_code in RQ3_BASE.items():
        if code not in by or base_code not in by:
            continue
        b = {d["packet_id"]: d for d in by[base_code]}
        other = {d["packet_id"]: d for d in by[code]}
        common_all = sorted(set(b) & set(other))
        common_j = [p for p in common_all if b[p]["judged"] and other[p]["judged"]]
        entry = {"baseline": base_code, "n_all": len(common_all), "n_judged": len(common_j)}
        for key in ("C", "S"):
            da = [(other[p][key] or 0.0) - (b[p][key] or 0.0) for p in common_all]
            dj = [other[p][key] - b[p][key] for p in common_j]
            entry[key] = {"all": mean(da), "all_ci": boot_mean(da), "judged": mean(dj), "judged_ci": boot_mean(dj)}
        res["paired_rq3"][code] = entry
    # element types (judged, weighted completeness / support over elements)
    for code, *_ in CONDITIONS:
        res["strata"][code] = {}
        for s in STRATA:
            es = [e for e in elements if e["condition"] == code and e["stratum"] == s]
            c = [wscore({k: e[f"c_{k}"] for k in ("pass", "partial", "fail")}) for e in es]
            sp = [wscore({k: e[f"s_{k}"] for k in ("pass", "partial", "fail")}) for e in es]
            res["strata"][code][s] = {"n": len(es), "C": mean(c), "S": mean(sp)}
    # check codes
    for kind in ("repair_codes", "diagnostic_codes", "error_codes", "finding_stages"):
        table = defaultdict(Counter)
        for d in decisions:
            for c in filter(None, d[kind].split("|")):
                table[c][d["condition"]] += 1
        res["codes"][kind] = {c: dict(v) for c, v in sorted(table.items(), key=lambda kv: -sum(kv[1].values()))}
    return res


# ---------- HTML ----------

E = html.escape


def f2(x, d=2):
    return "–" if x is None else f"{x:.{d}f}"


def ci(c, d=2):
    return "" if not c else f"[{c[0]:.{d}f}, {c[1]:.{d}f}]"


def k(x):
    return "–" if x is None else (f"{x / 1e6:.2f}M" if x >= 1e6 else f"{x / 1e3:.1f}k" if x >= 1e3 else f"{x:.0f}")


def stacked_bars(rows, parts, width=620, row_h=26, label_w=70):
    """rows: [(label, {part: value}, tip_extra)], parts: [(key, label, css var)]; 100% stacked."""
    h = len(rows) * (row_h + 8) + 4
    svg = [f"<svg viewBox='0 0 {width} {h}' width='100%' role='img'>"]
    plot = width - label_w - 10
    for i, (label, vals, _) in enumerate(rows):
        y = i * (row_h + 8) + 2
        total = sum(vals.values()) or 1
        svg.append(f"<text x='{label_w - 8}' y='{y + row_h / 2 + 4}' text-anchor='end' class='tick'>{E(label)}</text>")
        x = label_w
        for key, name, color in parts:
            v = vals.get(key, 0)
            w = plot * v / total
            if w <= 0:
                continue
            tip = f"{label} · {name}: {v} ({v / total:.0%})"
            svg.append(f"<rect x='{x + 1:.1f}' y='{y}' width='{max(w - 2, 0.5):.1f}' height='{row_h}' rx='3' "
                       f"style='fill:var({color})' data-tip='{E(tip)}'/>")
            if w > 34:
                svg.append(f"<text x='{x + w / 2:.1f}' y='{y + row_h / 2 + 4}' text-anchor='middle' class='inbar'>{v}</text>")
            x += w
    svg.append("</svg>")
    legend = "".join(f"<span class='key'><i style='background:var({c})'></i>{E(n)}</span>" for _, n, c in parts)
    return f"<div class='legend'>{legend}</div>" + "".join(svg)


def dot_ci(rows, lo=0.3, hi=1.0, width=620, label_w=70, row_h=24):
    """rows: [(label, all, all_ci, judged, judged_ci)] on one 0..1 scale."""
    h = len(rows) * row_h + 30
    plot = width - label_w - 16
    X = lambda v: label_w + (v - lo) / (hi - lo) * plot
    svg = [f"<svg viewBox='0 0 {width} {h}' width='100%' role='img'>"]
    t = lo
    while t <= hi + 1e-9:
        svg.append(f"<line x1='{X(t):.1f}' x2='{X(t):.1f}' y1='0' y2='{h - 22}' class='grid'/>"
                   f"<text x='{X(t):.1f}' y='{h - 6}' text-anchor='middle' class='tick'>{t:.1f}</text>")
        t += 0.1
    for i, (label, a, aci, j, jci) in enumerate(rows):
        y = i * row_h + 12
        svg.append(f"<text x='{label_w - 8}' y='{y + 4}' text-anchor='end' class='tick'>{E(label)}</text>")
        for v, c, cls, name, dy in ((a, aci, "s1", "all 100", -4), (j, jci, "s2", "judged only", 4)):
            if v is None:
                continue
            if c:
                svg.append(f"<line x1='{X(c[0]):.1f}' x2='{X(c[1]):.1f}' y1='{y + dy}' y2='{y + dy}' class='whisk {cls}'/>")
            tip = f"{label} · {name}: {v:.3f} {ci(c, 3)}"
            svg.append(f"<circle cx='{X(v):.1f}' cy='{y + dy}' r='5' class='dot {cls}' data-tip='{E(tip)}'/>")
    svg.append("</svg>")
    legend = ("<div class='legend'><span class='key'><i style='background:var(--s1)'></i>all 100 decisions (no SR = 0)</span>"
              "<span class='key'><i style='background:var(--s2)'></i>judged decisions only</span></div>")
    return legend + "".join(svg)


def scatter(points, xlab, ylab, width=620, height=300):
    """points: [(label, x, y)]; one series, direct labels."""
    xs, ys = [p[1] for p in points], [p[2] for p in points]
    x0, x1 = 0, max(xs) * 1.1
    y0, y1 = min(ys) - 0.05, max(ys) + 0.05
    L, B, T, R = 56, 36, 10, 20
    X = lambda v: L + (v - x0) / (x1 - x0) * (width - L - R)
    Y = lambda v: height - B - (v - y0) / (y1 - y0) * (height - B - T)
    svg = [f"<svg viewBox='0 0 {width} {height}' width='100%' role='img'>"]
    for i in range(5):
        v = y0 + (y1 - y0) * i / 4
        svg.append(f"<line x1='{L}' x2='{width - R}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' class='grid'/>"
                   f"<text x='{L - 6}' y='{Y(v) + 4:.1f}' text-anchor='end' class='tick'>{v:.2f}</text>")
    for i in range(5):
        v = x0 + (x1 - x0) * i / 4
        svg.append(f"<text x='{X(v):.1f}' y='{height - B + 16}' text-anchor='middle' class='tick'>{k(v)}</text>")
    svg.append(f"<text x='{(L + width - R) / 2}' y='{height - 4}' text-anchor='middle' class='tick'>{E(xlab)}</text>")
    svg.append(f"<text x='12' y='{(height - B) / 2}' text-anchor='middle' class='tick' transform='rotate(-90 12 {(height - B) / 2})'>{E(ylab)}</text>")
    placed = []  # nudge labels of near-identical points apart
    for label, x, y in sorted(points, key=lambda p: -p[2]):
        lx, ly = X(x) + 9, Y(y) + 4
        while any(abs(lx - px) < 48 and abs(ly - py) < 13 for px, py in placed):
            ly += 13
        placed.append((lx, ly))
        svg.append(f"<circle cx='{X(x):.1f}' cy='{Y(y):.1f}' r='6' class='dot s1' data-tip='{E(label)}: {k(x)} tokens, {y:.3f}'/>"
                   f"<text x='{lx:.1f}' y='{ly:.1f}' class='tick lab'>{E(label)}</text>")
    svg.append("</svg>")
    return "".join(svg)


def table(head, rows, cls=""):
    return (f"<div class='tw'><table class='{cls}'><thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


def heat(v, lo=0.4, hi=0.9):
    if v is None:
        return "<td class='na'>–</td>"
    a = max(0.0, min(1.0, (v - lo) / (hi - lo)))
    return f"<td style='background:color-mix(in srgb, var(--s1) {a * 55:.0f}%, transparent)'>{v:.2f}</td>"


def render(res, agreement):
    C = res["conditions"]
    meta = {c[0]: c for c in CONDITIONS}
    order = [c[0] for c in CONDITIONS]
    parts = []

    # 1 setup
    parts.append("<h2 id='setup'>1. Conditions and data</h2><p>Every condition translates the same 100 test decisions "
                 "(test100, unseen). The SR is written back to text by DeepSeek v4.1 Flash 1017 (OpenRouter DeepInfra fp8, temperature 0) "
                 f"and judged per element consideration by {E(JUDGES[JUDGE])}: completeness per passage, support per sentence.</p>")
    parts.append(table(["code", "RQ", "model", "workflow", "translation calls / decision", "translation run"],
                       [[f"<b>{c}</b>", meta[c][1], meta[c][2], meta[c][3], f2(C[c]["tokens"]["calls_per_decision"], 1),
                         f"<code>{E(meta[c][4])}</code>"] for c in order]))

    # 2 outcomes and checks
    out_parts = [("succeeded", "SR, no findings", "--o1"), ("succeeded_with_findings", "SR with findings", "--o2"),
                 ("failed_final_sr", "SR failed final check", "--o3"), ("failed_no_sr", "no SR", "--o4")]
    parts.append("<h2 id='outcomes'>2. Run outcomes and checks</h2>"
                 "<p>What the deterministic checks say about each decision's SR. "
                 "<i>Findings</i> are repairs (the checker fixed something, e.g. an undeclared reference) or diagnostics "
                 "(something it reports but does not fix, e.g. a source quote not found). Only SRs that pass the final check are reconstructed and judged.</p>")
    for title, codes in (("RQ2 · workflows on Qwen3.5-9B", RQ2), ("RQ1 · models on the staged workflow (a3)", RQ1),
                         ("RQ3 · fine-tuned students and their untuned baselines", RQ3)):
        rows = [(c, C[c]["outcomes"], "") for c in codes]
        parts.append(f"<div class='card'><div class='cap'>{title}: outcome per decision (n = 100 each)</div>{stacked_bars(rows, out_parts)}</div>")
    parts.append(table(["code", "SR produced", "no findings", "with findings", "failed final check", "no SR",
                        "SRs with repairs", "repairs / SR", "SRs with diagnostics", "diagnostics / SR", "failure categories"],
                       [[f"<b>{c}</b>", C[c]["produced"], C[c]["outcomes"].get("succeeded", 0), C[c]["outcomes"].get("succeeded_with_findings", 0),
                         C[c]["outcomes"].get("failed_final_sr", 0), C[c]["outcomes"].get("failed_no_sr", 0),
                         C[c]["srs_with_repairs"], f2(C[c]["repairs_per_sr"], 1), C[c]["srs_with_diagnostics"], f2(C[c]["diagnostics_per_sr"], 1),
                         ", ".join(f"{E(k_)} {v}" for k_, v in sorted(C[c]["failure_categories"].items(), key=lambda kv: -kv[1]))]
                        for c in order]))
    for kind, title in (("repair_codes", "Repair codes (decisions with the code)"),
                        ("diagnostic_codes", "Diagnostic codes (decisions with the code)"),
                        ("error_codes", "Final-check error codes (decisions with the code)"),
                        ("finding_stages", "Where findings arise (decisions with a finding in the stage)")):
        codes = res["codes"][kind]
        if not codes:
            continue
        parts.append(f"<h3>{title}</h3>" + table(["code"] + order, [[f"<code>{E(cd)}</code>"] + [v.get(c, "") for c in order]
                                                                     for cd, v in list(codes.items())[:14]], "num"))

    # 3 tokens
    parts.append("<h2 id='tokens'>3. Tokens</h2><p>Translation tokens are the SLM's own calls (input + output, all attempts, "
                 "failed decisions included). <i>Per final SR</i> divides all translation tokens of the 100 decisions by the number of SRs "
                 "produced, so failures make each usable SR more expensive. Reconstruction and judging are evaluation cost, shown separately.</p>")
    tok_parts = [("tr", "translation (per final SR)", "--s1"), ("rc", "reconstruction (per judged SR)", "--s2"), ("jd", "judge (per judged SR)", "--s3")]
    rows = []
    for c in order:
        t = C[c]["tokens"]
        rows.append((c, {"tr": round(t["per_final_sr"] or 0), "rc": round(t["reconstruction_per_judged"] or 0),
                         "jd": round(t["judge_per_judged"] or 0)}, ""))
    parts.append(f"<div class='card'><div class='cap'>Tokens per usable SR, by step</div>{abs_bars(rows, tok_parts)}</div>")
    parts.append(table(["code", "calls", "calls / decision", "tokens / call", "output tokens / call", "tokens / decision",
                        "tokens / final SR", "input : output", "translation total", "reconstruction total", "judge calls", "judge total"],
                       [[f"<b>{c}</b>", t["translation_calls"], f2(t["calls_per_decision"], 1), k(t["per_call"]), k(t["output_per_call"]),
                         k(t["per_decision"]), k(t["per_final_sr"]),
                         f"{t['translation_input'] / max(1, t['translation_output']):.1f} : 1",
                         k(t["translation_total"]), k(t["reconstruction_total"]), t["judge_calls"], k(t["judge_total"])]
                        for c in order for t in [C[c]["tokens"]]], "num"))
    stage_rows = []
    for c in order:
        total = sum(v["total"] for v in C[c]["stages"].values()) or 1
        for fam, v in C[c]["stages"].items():
            stage_rows.append([f"<b>{c}</b>", E(fam), v["calls"], f2(v["calls"] / max(1, v["decisions"]), 1), k(v["total"] / max(1, v["calls"])),
                               k(v["output"] / max(1, v["calls"])), k(v["total"]), f"{v['total'] / total:.0%}"])
    parts.append("<h3>Translation tokens per stage (the case's accepted attempt)</h3>"
                 + table(["code", "stage", "calls", "calls / decision", "tokens / call", "output / call", "total", "share"], stage_rows, "num"))
    incomplete = [f"{c} {s}" for c in order for s, ok in C[c]["tokens"]["usage_complete"].items() if not ok]
    if incomplete:
        parts.append(f"<p class='note'>Usage not complete (some attempts reported no tokens, e.g. cut-off or retried calls): {E(', '.join(incomplete))}. "
                     "Totals are a lower bound there.</p>")

    # 4 assessment
    parts.append(f"<h2 id='assessment'>4. Assessment ({E(JUDGES[JUDGE])})</h2><p>Score per decision = mean over its units of pass 1, partial 0.5, fail 0; "
                 "then the mean over decisions with a 95% bootstrap interval.</p>")
    for key, name in (("C", "Completeness (passages)"), ("S", "Support (sentences)")):
        for title, codes in (("RQ2", RQ2), ("RQ1", RQ1), ("RQ3", RQ3)):
            rows = [(c, C[c][key]["all"], C[c][key]["all_ci"], C[c][key]["judged"], C[c][key]["judged_ci"]) for c in codes]
            parts.append(f"<div class='card'><div class='cap'>{name} · {title}</div>{dot_ci(rows, lo=0.4 if title == 'RQ2' else 0.0)}</div>")
    parts.append(table(["code", "judged", "C all 100", "C judged", "S all 100", "S judged",
                        "C strict (share pass, judged)", "S strict (share pass, judged)"],
                       [[f"<b>{c}</b>", C[c]["judged"], f"{f2(C[c]['C']['all'], 3)} <span class='ci'>{ci(C[c]['C']['all_ci'])}</span>",
                         f"{f2(C[c]['C']['judged'], 3)} <span class='ci'>{ci(C[c]['C']['judged_ci'])}</span>",
                         f"{f2(C[c]['S']['all'], 3)} <span class='ci'>{ci(C[c]['S']['all_ci'])}</span>",
                         f"{f2(C[c]['S']['judged'], 3)} <span class='ci'>{ci(C[c]['S']['judged_ci'])}</span>",
                         f2(C[c]["C_strict"]["judged"], 3), f2(C[c]["S_strict"]["judged"], 3)]
                        for c in order], "num"))
    parts.append(f"<h3>Paired differences against {BASE} (same decisions; positive = better than {BASE})</h3>")
    parts.append(table(["code", "ΔC all 100", "ΔS all 100", "n", "ΔC judged", "ΔS judged", "n judged"],
                       [[f"<b>{c}</b>", f"{f2(p['C']['all'], 3)} <span class='ci'>{ci(p['C']['all_ci'], 3)}</span>",
                         f"{f2(p['S']['all'], 3)} <span class='ci'>{ci(p['S']['all_ci'], 3)}</span>", p["n_all"],
                         f"{f2(p['C']['judged'], 3)} <span class='ci'>{ci(p['C']['judged_ci'], 3)}</span>",
                         f"{f2(p['S']['judged'], 3)} <span class='ci'>{ci(p['S']['judged_ci'], 3)}</span>", p["n_judged"]]
                        for c, p in res["paired"].items()], "num"))
    parts.append("<h3>RQ3: each student against its untuned baseline (same decisions; positive = better than the baseline)</h3>")
    parts.append(table(["code", "baseline", "ΔC all 100", "ΔS all 100", "n", "ΔC judged", "ΔS judged", "n judged"],
                       [[f"<b>{c}</b>", p["baseline"], f"{f2(p['C']['all'], 3)} <span class='ci'>{ci(p['C']['all_ci'], 3)}</span>",
                         f"{f2(p['S']['all'], 3)} <span class='ci'>{ci(p['S']['all_ci'], 3)}</span>", p["n_all"],
                         f"{f2(p['C']['judged'], 3)} <span class='ci'>{ci(p['C']['judged_ci'], 3)}</span>",
                         f"{f2(p['S']['judged'], 3)} <span class='ci'>{ci(p['S']['judged_ci'], 3)}</span>", p["n_judged"]]
                        for c, p in res["paired_rq3"].items()], "num"))
    lab =[("pass", "pass", "--l1"), ("partial", "partial", "--l2"), ("fail", "fail", "--l3")]
    for side, name in (("completeness", "Completeness labels (passages)"),
                       ("support", "Support labels (sentences)")):
        rows = [(c, C[c][f"units_{side}"], "") for c in order]
        parts.append(f"<div class='card'><div class='cap'>{name}: share of units per label</div>{stacked_bars(rows, lab)}</div>")
    st_rows = []
    for c in order:
        row = [f"<b>{c}</b>"]
        for s in STRATA:
            v = res["strata"][c][s]
            row.append(heat(v["C"]).replace("</td>", f" <span class='ci'>n {v['n']}</span></td>") if v["n"] else "<td class='na'>–</td>")
        st_rows.append(row)
    parts.append("<h3>Completeness by element type (judged element considerations; mean per element)</h3>"
                 "<div class='tw'><table class='num'><thead><tr><th>code</th>" + "".join(f"<th>{s}</th>" for s in STRATA)
                 + "</tr></thead><tbody>" + "".join("<tr>" + "".join(x if x.startswith("<td") else f"<td>{x}</td>" for x in r) + "</tr>"
                                                    for r in st_rows) + "</tbody></table></div>")

    # 5 SR structure and cost-effectiveness
    parts.append("<h2 id='structure'>5. SR structure (what faithfulness cannot see)</h2><p>Means over produced SRs. Long slots are SPO "
                 "slots whose text (object label resolved) has 8 or more words: a sign of source text copied into the SR instead of "
                 "being broken into statements. Reconstruction faithfulness rewards copying, so read the scores next to these.</p>")
    parts.append(table(["code", "statements / SR", "objects / SR", "words per slot", "long slots", "clean SRs (no findings)"],
                       [[f"<b>{c}</b>", f2(C[c]["statements"], 0), f2(C[c]["objects"], 0), f2(C[c]["words_per_slot"]),
                         f"{(C[c]['long_slot_share'] or 0):.0%}", C[c]["outcomes"].get("succeeded", 0)] for c in order], "num"))
    pts = [(c, C[c]["tokens"]["per_final_sr"], C[c]["C"]["all"]) for c in order if C[c]["tokens"]["per_final_sr"]]
    parts.append(f"<div class='card'><div class='cap'>Cost against completeness (all 100)</div>"
                 f"{scatter(pts, 'translation tokens per final SR', 'completeness, all 100')}</div>")

    # 6 judge reliability
    if agreement:
        sc = agreement["scopes"]
        rows = []
        for name, label in (("completeness", "completeness"), ("support", "support")):
            if name not in sc:
                continue
            m, cc = sc[name]["reference_vs_judge"], sc[name]["ci"]
            rows.append([label, m["n"], f"{f2(m['binary_kappa'])} <span class='ci'>{ci(cc.get('binary_kappa'))}</span>",
                         f"{f2(m['sensitivity'])} <span class='ci'>{ci(cc.get('sensitivity'))}</span>", f2(m["specificity"]),
                         f2(m["kappa"]), f2(m["quadratic_kappa"]), f2(m["auc"])])
        bias = []
        for name in ("completeness", "support"):
            if name in sc:
                s = sc[name]
                bias.append([name] + [f"{f2(s['judge_minus_reference'].get(c))} / {f2(s['per_condition'].get(c, {}).get('sensitivity'))}"
                                      for c in ("a0", "a1", "a2fix", "a3")])
        parts.append("<h2 id='judge'>6. How far to trust the judge</h2><p>Manual review: 15 element considerations × Q9-a0/a1/a2/a3 "
                     f"({agreement['sections']} sections). Reference here: <b>Claude's labels (provisional)</b>; the author's blind labels replace them "
                     "when done. Pass vs not pass; decision rule κ ≥ 0.61 and sensitivity ≥ 0.70.</p>"
                     + table(["scope", "units", "κ pass/not", "sensitivity", "specificity", "κ 3 labels", "quadratic κ", "AUC"], rows, "num")
                     + "<h3>Judge minus reference (share pass) / sensitivity, per condition</h3>"
                     + table(["side", "Q9-a0", "Q9-a1", "Q9-a2", "Q9-a3"], bias, "num")
                     + "<p class='note'>A judge more lenient on one condition than another shifts that condition's score by about this much; "
                       "differences between conditions smaller than these shifts are not safe to rank.</p>")

    # 7 notes
    parts.append("""<h2 id='notes'>7. Reading guide for Chapter 4</h2><ul>
<li><b>Order of results:</b> outcomes and checks (did a usable SR come out?) → cost → faithfulness (all 100 first, judged-only second) → SR structure → judge reliability as the frame for how small a difference can be trusted.</li>
<li><b>All 100 vs judged only:</b> all 100 answers "what does a user get from this condition"; judged only answers "how faithful is an SR when one comes out". Report both; a condition can lead one and trail the other.</li>
<li><b>Paired differences</b> against Q9-a3 are the comparison to cite: same decisions, so decision difficulty cancels out.</li>
<li><b>Limitations to state:</b> faithfulness is measured through a strong verbalizer and rewards copying (section 5); partial covers small and large losses alike; the judge's leniency differs by condition (section 6); support is near its ceiling.</li>
<li><b>Further analysis</b> from the CSVs: score by element type, by decision length, by number of findings; failure categories per model; tokens per stage; agreement per condition.</li>
</ul>""")
    return parts


def abs_bars(rows, parts, width=620, row_h=22, label_w=70):
    """Stacked absolute bars (same scale for all rows)."""
    top = max(sum(v.values()) for _, v, _ in rows) or 1
    h = len(rows) * (row_h + 8) + 24
    plot = width - label_w - 60
    svg = [f"<svg viewBox='0 0 {width} {h}' width='100%' role='img'>"]
    for i in range(5):
        v = top * i / 4
        x = label_w + plot * i / 4
        svg.append(f"<line x1='{x:.1f}' x2='{x:.1f}' y1='0' y2='{h - 20}' class='grid'/><text x='{x:.1f}' y='{h - 6}' text-anchor='middle' class='tick'>{k(v)}</text>")
    for i, (label, vals, _) in enumerate(rows):
        y = i * (row_h + 8) + 2
        svg.append(f"<text x='{label_w - 8}' y='{y + row_h / 2 + 4}' text-anchor='end' class='tick'>{E(label)}</text>")
        x = label_w
        for key, name, color in parts:
            v = vals.get(key, 0)
            w = plot * v / top
            if w <= 0:
                continue
            svg.append(f"<rect x='{x + 1:.1f}' y='{y}' width='{max(w - 2, 0.5):.1f}' height='{row_h}' rx='3' style='fill:var({color})' "
                       f"data-tip='{E(label)} · {E(name)}: {k(v)}'/>")
            x += w
        svg.append(f"<text x='{x + 6:.1f}' y='{y + row_h / 2 + 4}' class='tick'>{k(sum(vals.values()))}</text>")
    svg.append("</svg>")
    legend = "".join(f"<span class='key'><i style='background:var({c})'></i>{E(n)}</span>" for _, n, c in parts)
    return f"<div class='legend'>{legend}</div>" + "".join(svg)


CSS = """
:root{--bg:#f7f7f5;--surface:#ffffff;--text:#191919;--muted:#666666;--border:#e4e4e0;--grid:#ececec;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--o1:#1757ac;--o2:#84b9f3;--o3:#f2a600;--o4:#f47230;--l1:#257de0;--l2:#b4b4b4;--l3:#ec4647}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#111111;--surface:#191919;--text:#efefef;--muted:#9c9c9c;--border:#2c2c2c;--grid:#262626;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--o1:#338ced;--o2:#1b64be;--o3:#d28e05;--o4:#e76624;--l1:#338ced;--l2:#6b6b6b;--l3:#eb6263}}
:root[data-theme="dark"]{--bg:#111111;--surface:#191919;--text:#efefef;--muted:#9c9c9c;--border:#2c2c2c;--grid:#262626;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--o1:#338ced;--o2:#1b64be;--o3:#d28e05;--o4:#e76624;--l1:#338ced;--l2:#6b6b6b;--l3:#eb6263}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1080px;margin:0 auto;padding:16px 16px 60px}h1{font-size:22px;margin:8px 0 4px}h2{font-size:18px;margin:36px 0 6px;padding-top:6px;border-top:1px solid var(--border)}
h3{font-size:14px;margin:18px 0 6px}p{max-width:820px}.note{color:var(--muted);font-size:13px}nav a{margin-right:12px;color:var(--s1);text-decoration:none;font-size:13px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:12px 14px;margin:10px 0}.cap{font-size:12px;color:var(--muted);margin-bottom:6px;font-weight:600}
.tw{overflow-x:auto;margin:8px 0}table{border-collapse:collapse;font-variant-numeric:tabular-nums;background:var(--surface);font-size:13px}
th,td{padding:5px 9px;border-bottom:1px solid var(--border);text-align:left;white-space:nowrap}th{color:var(--muted);font-weight:600;font-size:12px}
table.num td:not(:first-child),table.num th:not(:first-child){text-align:right}.ci{color:var(--muted);font-size:11px}.na{color:var(--muted)}
code{font-size:12px}.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:var(--muted);margin-bottom:6px}.key i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
svg{display:block;max-width:760px}svg text.tick{font-size:11px;fill:var(--muted)}svg text.lab{fill:var(--text)}svg text.inbar{font-size:10px;fill:#fff;pointer-events:none}
svg .grid{stroke:var(--grid);stroke-width:1}svg .dot{stroke:var(--surface);stroke-width:2}svg .dot.s1{fill:var(--s1)}svg .dot.s2{fill:var(--s2)}
svg .whisk{stroke-width:2}svg .whisk.s1{stroke:var(--s1)}svg .whisk.s2{stroke:var(--s2)}svg [data-tip]:hover{opacity:.8}
#tip{position:fixed;pointer-events:none;background:var(--surface);color:var(--text);border:1px solid var(--border);border-radius:6px;padding:4px 8px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;z-index:9}
"""

JS = """
const tip=document.getElementById('tip');
document.addEventListener('pointermove',e=>{const t=e.target.closest('[data-tip]');
if(!t){tip.style.display='none';return}tip.textContent=t.dataset.tip;tip.style.display='block';
tip.style.left=Math.min(e.clientX+12,innerWidth-tip.offsetWidth-8)+'px';tip.style.top=(e.clientY+12)+'px'});
"""


def main() -> int:
    global JUDGE, OUT, CONDITIONS, RQ1, RQ2, RQ3
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("conditions", nargs="*", help="condition codes or prefixes (default: all)")
    parser.add_argument("--judge", choices=sorted(JUDGES), default="subq")
    parser.add_argument("--out", type=Path, help="output folder (default runs/report/<judge>/)")
    args = parser.parse_args()
    JUDGE = args.judge
    # Another condition list never writes over the Chapter 4 report: runs/report/<list>/<judge>/.
    default = OUT / JUDGE if CONDITIONS_FILE.name == "conditions.json" else OUT / CONDITIONS_FILE.stem / JUDGE
    if args.conditions:   # a part of the conditions never writes over the whole report
        default = OUT / "selected" / JUDGE
    OUT = args.out.resolve() if args.out else default
    CONDITIONS = resolve_conditions(args.conditions)
    codes = {c[0] for c in CONDITIONS}
    RQ1, RQ2, RQ3 = ([c for c in group if c in codes] for group in (RQ1, RQ2, RQ3))
    runs = RUNS
    decisions, elements, stages, run_usage = collect(runs)
    res = analyse(decisions, elements, stages, run_usage)
    res["judge"] = JUDGES[JUDGE]
    agreement = None  # judge agreement with the manual review is reported elsewhere
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (("decisions.csv", decisions), ("elements.csv", elements)):
        fields = sorted({k_ for r in rows for k_ in r}, key=lambda f: list(rows[0]).index(f) if f in rows[0] else 999)
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    with open(OUT / "stages.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["condition", "stage", "decisions", "calls", "input", "output", "total"])
        for c, fams in stages.items():
            for fam, v in fams.items():
                w.writerow([c, fam, v["decisions"], v["calls"], v["input"], v["output"], v["total"]])
    (OUT / "summary.json").write_text(json.dumps(res, indent=1, default=dict), encoding="utf-8")
    body = render(res, agreement)
    page = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>Chapter 4 results</title><style>{CSS}</style></head><body><main>"
            "<h1>Chapter 4 results: SR translation on test100</h1>"
            "<p class='note'>Generated by <code>scripts/eval/03_score.py</code> from saved runs only. Data: decisions.csv, elements.csv, stages.csv, summary.json next to this page.</p>"
            "<nav><a href='#setup'>Conditions</a><a href='#outcomes'>Outcomes</a><a href='#tokens'>Tokens</a><a href='#assessment'>Assessment</a>"
            "<a href='#structure'>SR structure</a><a href='#judge'>Judge</a><a href='#notes'>Reading guide</a></nav>"
            + "".join(body) + f"</main><div id='tip'></div><script>{JS}</script></body></html>")
    (OUT / "index.html").write_text(page, encoding="utf-8")
    for c, e in res["conditions"].items():
        print(f"{c}: SR {e['produced']:3d} judged {e['judged']:3d}  C {f2(e['C']['all'], 3)}/{f2(e['C']['judged'], 3)}  "
              f"S {f2(e['S']['all'], 3)}/{f2(e['S']['judged'], 3)}  tokens/SR {k(e['tokens']['per_final_sr'])}")
    print(f"-> {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
