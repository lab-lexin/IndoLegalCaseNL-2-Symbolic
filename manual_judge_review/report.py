"""Agreement between the author's labels, Claude's labels and the judge.

Reads pack/ and labels/labels.json (saved from label.html). Only committed
sections count. Writes report/units.csv, report/disagreements.csv,
report/agreement.json and report/report.html. No model calls.

  python -B -X utf8 manual_judge_review/report.py
  python -B -X utf8 manual_judge_review/report.py --labels path/to/labels.json

Reference = your blind label (before seeing Claude's). Your final label is
reported as a second view. Intervals: 95% percentile bootstrap over sections
(units in one section are not independent).
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDINAL = {"fail": 0, "partial": 1, "pass": 2}
SIDES = {"C": "completeness", "S": "support"}
BOOT = 2000


def kappa(pairs):
    if not pairs:
        return None
    cats = sorted({x for p in pairs for x in p})
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pa, pb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(pa[c] / n * pb[c] / n for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)


def weighted_kappa(pairs):
    """Linear weights on fail < partial < pass; pairs with uncertain are left out."""
    pairs = [(a, b) for a, b in pairs if a in ORDINAL and b in ORDINAL]
    if not pairs:
        return None
    n = len(pairs)
    w = lambda a, b: 1 - abs(ORDINAL[a] - ORDINAL[b]) / 2
    po = sum(w(a, b) for a, b in pairs) / n
    pa, pb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(pa[x] / n * pb[y] / n * w(x, y) for x in ORDINAL for y in ORDINAL)
    return None if pe == 1 else (po - pe) / (1 - pe)


def ac1(pairs, categories):
    """Gwet's AC1 with the given category set."""
    if not pairs:
        return None
    n, q = len(pairs), len(categories)
    po = sum(a == b for a, b in pairs) / n
    pa, pb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pi = {c: (pa[c] + pb[c]) / (2 * n) for c in categories}
    pe = sum(p * (1 - p) for p in pi.values()) / (q - 1)
    return None if pe == 1 else (po - pe) / (1 - pe)


def binary(pairs):
    return [("pass" if a == "pass" else "not", "pass" if b == "pass" else "not") for a, b in pairs]


def detection(pairs):
    """Reference = first label. Sensitivity: judge says not-pass when you do."""
    bp = binary(pairs)
    pos = [b for a, b in bp if a == "not"]
    neg = [b for a, b in bp if a == "pass"]
    sens = sum(b == "not" for b in pos) / len(pos) if pos else None
    spec = sum(b == "pass" for b in neg) / len(neg) if neg else None
    bacc = (sens + spec) / 2 if sens is not None and spec is not None else None
    return {"sensitivity": sens, "specificity": spec, "balanced_accuracy": bacc, "defects": len(pos)}


def metrics(pairs):
    cats = ["pass", "partial", "fail"] + (["uncertain"] if any("uncertain" in p for p in pairs) else [])
    out = {"n": len(pairs), "agreement": sum(a == b for a, b in pairs) / len(pairs) if pairs else None,
           "kappa": kappa(pairs), "weighted_kappa": weighted_kappa(pairs), "ac1": ac1(pairs, cats),
           "binary_kappa": kappa(binary(pairs)), "binary_ac1": ac1(binary(pairs), ["pass", "not"])}
    out.update(detection(pairs))
    return out


def strict(labels):
    labels = [x for x in labels if x != "uncertain"]
    return sum(x == "pass" for x in labels) / len(labels) if labels else None


def bootstrap(rows, fn, seed=20261130):
    """fn(rows) -> dict of numbers; resample sections."""
    sections = sorted({r["section"] for r in rows})
    by = {s: [r for r in rows if r["section"] == s] for s in sections}
    rng = random.Random(seed)
    samples = []
    for _ in range(BOOT):
        pick = [r for s in rng.choices(sections, k=len(sections)) for r in by[s]]
        samples.append(fn(pick))
    ci = {}
    for key in samples[0]:
        values = sorted(v[key] for v in samples if isinstance(v.get(key), (int, float)))
        if len(values) > BOOT * 0.5:
            ci[key] = [values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]]
    return ci


def judge_minus_you(rows):
    out = {}
    for cond in sorted({r["condition"] for r in rows}):
        groups = {}
        for r in rows:
            if r["condition"] == cond:
                groups.setdefault((r["section"], r["version"]), []).append(r)
        diffs = []
        for units in groups.values():
            y, j = strict([u["you_blind"] for u in units]), strict([u["judge"] for u in units])
            if y is not None and j is not None:
                diffs.append(j - y)
        out[cond] = sum(diffs) / len(diffs) if diffs else None
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--labels", default=str(HERE / "labels" / "labels.json"))
    args = parser.parse_args()
    pack = HERE / "pack"
    public = json.loads((pack / "sections.json").read_text(encoding="utf-8"))
    key = json.loads((pack / "key.json").read_text(encoding="utf-8"))["sections"]
    claude = json.loads((pack / "claude_labels.json").read_text(encoding="utf-8"))["sections"]
    mine = json.loads(Path(args.labels).read_text(encoding="utf-8"))
    if mine.get("pack_id") != public["pack_id"]:
        print("warning: labels.json is for a different pack id")

    rows = []
    for s in public["sections"]:
        rec = mine["sections"].get(s["uid"])
        if not rec or not rec.get("committed_at"):
            continue
        texts = {("C", p["id"]): p["text"] for p in s["passages"]}
        for letter, sentences in s["versions"].items():
            meta = key[s["uid"]]["versions"][letter]
            for x in sentences:
                texts[("S", letter, x["id"])] = x["text"]
            units = [("C", p["id"]) for p in s["passages"]] + [("S", x["id"]) for x in sentences]
            for side, uid in units:
                u = rec["units"].get(f"{side}|{letter}|{uid}", {})
                j = meta["judge"][SIDES[side]].get(uid, {})
                c = ((claude.get(s["uid"], {}).get(letter, {}) or {}).get(SIDES[side], {}) or {}).get(uid) or {}
                rows.append({
                    "section": s["number"], "uid": s["uid"], "stratum": s["stratum"], "version": letter,
                    "condition": meta["condition"], "side": side, "unit": uid,
                    "you_blind": u.get("blind"), "you_final": u.get("final"), "chips": "|".join(u.get("chips") or []),
                    "note": u.get("note", ""), "claude": c.get("label"), "claude_reason": c.get("reason", ""),
                    "judge": j.get("label"), "judge_p_pass": (j.get("probabilities") or {}).get("pass"),
                    "text": texts.get((side, uid)) if side == "C" else texts.get((side, letter, uid)),
                })
    if not rows:
        print("no committed sections yet")
        return 1
    out = HERE / "report"
    out.mkdir(exist_ok=True)
    fields = list(rows[0])
    with open(out / "units.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    with open(out / "disagreements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        w.writerows(r for r in rows if r["you_blind"] != r["judge"])

    result = {"sections_committed": len({r["section"] for r in rows}), "sides": {}}
    for side, name in SIDES.items():
        rs = [r for r in rows if r["side"] == side and r["you_blind"] and r["judge"]]
        if not rs:
            continue
        main_pairs = lambda xs: [(r["you_blind"], r["judge"]) for r in xs]
        entry = {
            "you_vs_judge": metrics(main_pairs(rs)),
            "you_vs_judge_ci": bootstrap(rs, lambda xs: metrics(main_pairs(xs))),
            "you_final_vs_judge": metrics([(r["you_final"], r["judge"]) for r in rs if r["you_final"]]),
            "you_vs_claude": metrics([(r["you_blind"], r["claude"]) for r in rs if r["claude"]]),
            "claude_vs_judge": metrics([(r["claude"], r["judge"]) for r in rs if r["claude"]]),
            "confusion": {a: {b: sum(r["you_blind"] == a and r["judge"] == b for r in rs)
                              for b in ("pass", "partial", "fail", "uncertain")}
                          for a in ("pass", "partial", "fail", "uncertain")},
            "judge_minus_you": judge_minus_you(rs),
            "judge_minus_you_ci": bootstrap(rs, judge_minus_you),
            "per_condition": {c: metrics(main_pairs([r for r in rs if r["condition"] == c]))
                              for c in sorted({r["condition"] for r in rs})},
            "changed_after_reveal": sum(r["you_final"] != r["you_blind"] for r in rs),
            "changed_to_claude": sum(r["you_final"] != r["you_blind"] and r["you_final"] == r["claude"] for r in rs),
            "chips": Counter(c for r in rs if r["you_blind"] != "pass" for c in r["chips"].split("|") if c),
            "label_shares": {who: Counter(r[who] for r in rs) for who in ("you_blind", "claude", "judge")},
        }
        result["sides"][name] = entry
    (out / "agreement.json").write_text(json.dumps(result, indent=1, default=dict), encoding="utf-8")
    (out / "report.html").write_text(render(result), encoding="utf-8")
    print(f"{result['sections_committed']} committed sections, {len(rows)} units -> {out}")
    for name, e in result["sides"].items():
        m, ci = e["you_vs_judge"], e["you_vs_judge_ci"]
        print(f"{name}: n={m['n']} agreement {m['agreement']:.2f} kappa {fmt(m['kappa'])} {ci_text(ci.get('kappa'))}"
              f" AC1 {fmt(m['ac1'])} pass-vs-not bal.acc {fmt(m['balanced_accuracy'])}")
    return 0


def fmt(x):
    return "–" if x is None else f"{x:.2f}"


def ci_text(ci):
    return "" if not ci else f"[{ci[0]:.2f}, {ci[1]:.2f}]"


def render(result):
    css = """
    :root{--bg:#fafaf9;--fg:#1c1917;--muted:#78716c;--card:#fff;--border:#e7e5e4;--good:#16a34a;--warn:#d97706;--bar:#2563eb}
    @media (prefers-color-scheme:dark){:root{--bg:#0c0a09;--fg:#f5f5f4;--muted:#a8a29e;--card:#1c1917;--border:#292524;--bar:#60a5fa}}
    body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,sans-serif}
    main{max-width:1100px;margin:0 auto;padding:16px}
    h1{font-size:20px}h2{font-size:16px;margin-top:28px}
    .card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:14px;margin-top:10px}
    table{border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{padding:5px 8px;border-top:1px solid var(--border);text-align:right}
    td:first-child,th:first-child{text-align:left}th{color:var(--muted);font-weight:600;font-size:12px}
    .cm td{width:64px;text-align:center;border:1px solid var(--border)}.diag{background:color-mix(in srgb,var(--good) 30%,transparent)}
    .muted{color:var(--muted);font-size:12px}.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
    @media(max-width:800px){.two{grid-template-columns:1fr}}
    .bar{height:10px;background:var(--bar);border-radius:3px}
    .forest{position:relative;height:20px;border-left:1px solid var(--border);border-right:1px solid var(--border)}
    .zero{position:absolute;left:50%;top:0;bottom:0;border-left:1px dashed var(--muted)}
    .ci{position:absolute;top:9px;height:2px;background:var(--bar)}.pt{position:absolute;top:5px;width:10px;height:10px;margin-left:-5px;border-radius:50%;background:var(--bar)}
    """
    e = html.escape
    parts = [f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
             f"<title>Judge agreement</title><style>{css}</style></head><body><main>"
             f"<h1>Judge agreement report</h1><p class='muted'>{result['sections_committed']} committed sections. Reference: your blind labels. "
             f"Intervals: 95% bootstrap over sections ({BOOT} resamples).</p>"]
    for name, s in result["sides"].items():
        m, ci = s["you_vs_judge"], s["you_vs_judge_ci"]
        row = lambda label, k, mm=m, cc=ci: f"<tr><td>{label}</td><td>{fmt(mm.get(k))}</td><td>{ci_text(cc.get(k))}</td></tr>"
        cm = s["confusion"]
        used = [c for c in ("pass", "partial", "fail", "uncertain") if any(cm[c].values()) or any(cm[a][c] for a in cm)]
        cm_html = "<table class='cm'><tr><th>you \\ judge</th>" + "".join(f"<th>{c}</th>" for c in used) + "</tr>" + "".join(
            f"<tr><th>{a}</th>" + "".join(f"<td class='{'diag' if a == b else ''}'>{cm[a][b]}</td>" for b in used) + "</tr>" for a in used) + "</table>"
        pairs = "".join(f"<tr><td>{label}</td><td>{fmt(s[k]['kappa'])}</td><td>{fmt(s[k]['binary_ac1'])}</td><td>{s[k]['n']}</td></tr>"
                        for label, k in (("you vs judge", "you_vs_judge"), ("you (final) vs judge", "you_final_vs_judge"),
                                         ("you vs Claude", "you_vs_claude"), ("Claude vs judge", "claude_vs_judge")))
        forest = ""
        for cond, value in s["judge_minus_you"].items():
            if value is None:
                continue
            lo, hi = (s["judge_minus_you_ci"].get(cond) or [value, value])
            x = lambda v: max(0, min(100, 50 + v * 125))
            forest += (f"<div style='display:grid;grid-template-columns:70px 1fr 150px;gap:8px;align-items:center;margin:4px 0'>"
                       f"<span>{e(cond)}</span><div class='forest'><div class='zero'></div><div class='ci' style='left:{x(lo)}%;width:{x(hi) - x(lo)}%'></div>"
                       f"<div class='pt' style='left:{x(value)}%'></div></div><span class='muted'>{value:+.2f} [{lo:+.2f}, {hi:+.2f}]</span></div>")
        chips = s["chips"]
        top = max(chips.values()) if chips else 1
        chip_html = "".join(f"<div style='display:grid;grid-template-columns:110px 1fr 40px;gap:8px;align-items:center'><span>{e(k)}</span>"
                            f"<div class='bar' style='width:{v / top * 100:.0f}%'></div><span class='muted'>{v}</span></div>"
                            for k, v in sorted(chips.items(), key=lambda kv: -kv[1]))
        per_cond = "".join(f"<tr><td>{e(c)}</td><td>{v['n']}</td><td>{fmt(v['agreement'])}</td><td>{fmt(v['kappa'])}</td><td>{fmt(v['balanced_accuracy'])}</td></tr>"
                           for c, v in s["per_condition"].items())
        parts.append(
            f"<h2>{name.capitalize()}</h2><div class='two'><div class='card'><div class='muted'>Confusion matrix (rows: you, columns: judge)</div>{cm_html}</div>"
            f"<div class='card'><table><tr><th>you vs judge</th><th>value</th><th>95% CI</th></tr>"
            + row("units", "n") + row("agreement", "agreement") + row("Cohen κ", "kappa") + row("weighted κ (linear)", "weighted_kappa")
            + row("Gwet AC1", "ac1") + row("pass vs not: κ", "binary_kappa") + row("pass vs not: AC1", "binary_ac1")
            + row("defects caught (sensitivity)", "sensitivity") + row("specificity", "specificity") + row("balanced accuracy", "balanced_accuracy")
            + f"</table></div></div>"
            f"<div class='two'><div class='card'><div class='muted'>Who agrees with whom (κ, pass-vs-not AC1, n)</div><table><tr><th></th><th>κ</th><th>AC1 (2)</th><th>n</th></tr>{pairs}</table>"
            f"<p class='muted'>Changed after seeing Claude: {s['changed_after_reveal']} units, {s['changed_to_claude']} of them to Claude's label.</p></div>"
            f"<div class='card'><div class='muted'>Per configuration</div><table><tr><th></th><th>n</th><th>agree</th><th>κ</th><th>bal. acc.</th></tr>{per_cond}</table></div></div>"
            f"<div class='card'><div class='muted'>Judge minus you: strict score (share pass) per section-version, mean per configuration. Positive = judge more lenient.</div>{forest}</div>"
            f"<div class='card'><div class='muted'>What your non-pass labels were about (chips)</div>{chip_html or '<span class=muted>no chips</span>'}</div>")
    parts.append("</main></body></html>")
    return "".join(parts)


if __name__ == "__main__":
    raise SystemExit(main())
