"""Agreement between a reference annotator (you or Claude) and the judge.

Reads pack/ (sections, the hidden key with the judge's labels, Claude's labels) and,
for --reference you, labels/labels.json saved from label.html (only fully labelled
sections count; your blind label is your label before Claude's were first shown). Writes report/units.csv, report/disagreements.csv, report/agreement.json and
report/report.html. No model calls.

  python -B -X utf8 manual_judge_review/report.py                       # you (blind) vs judge
  python -B -X utf8 manual_judge_review/report.py --reference claude    # Claude vs judge, before you label

Scopes: completeness (every passage) and support. Intervals: 95% percentile bootstrap over sections (units in
one section are not independent). "not pass" (partial or fail) is the positive class
of the pass-vs-not measures: sensitivity = defects the judge catches.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = ("pass", "partial", "fail")
ORDINAL = {"fail": 0, "partial": 1, "pass": 2}
SIDES = {"C": "completeness", "S": "support"}
BOOT = 2000
# Decision rule (pass vs not, reference = the annotator): both must hold.
RULE = {"binary_kappa": 0.61, "sensitivity": 0.70}


# ---------- agreement measures (pairs = [(reference, judge), ...]) ----------

def _kappa(pairs, weight):
    pairs = [(a, b) for a, b in pairs if a in ORDINAL and b in ORDINAL]
    if not pairs:
        return None
    n = len(pairs)
    po = sum(weight(a, b) for a, b in pairs) / n
    pa, pb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(pa[x] / n * pb[y] / n * weight(x, y) for x in ORDINAL for y in ORDINAL)
    return None if pe == 1 else (po - pe) / (1 - pe)


def kappa(pairs):
    return _kappa(pairs, lambda a, b: float(a == b))


def linear_kappa(pairs):
    return _kappa(pairs, lambda a, b: 1 - abs(ORDINAL[a] - ORDINAL[b]) / 2)


def quadratic_kappa(pairs):
    return _kappa(pairs, lambda a, b: 1 - (abs(ORDINAL[a] - ORDINAL[b]) / 2) ** 2)


def nominal_kappa(pairs):
    """Cohen's kappa for any label set (used on pass/not)."""
    if not pairs:
        return None
    n, cats = len(pairs), {x for p in pairs for x in p}
    po = sum(a == b for a, b in pairs) / n
    pa, pb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(pa[c] / n * pb[c] / n for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)


def ac1(pairs, categories):
    """Gwet's AC1 with the given category set."""
    if not pairs:
        return None
    n, q = len(pairs), len(categories)
    po = sum(a == b for a, b in pairs) / n
    pa, pb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(((pa[c] + pb[c]) / (2 * n)) * (1 - (pa[c] + pb[c]) / (2 * n)) for c in categories) / (q - 1)
    return None if pe == 1 else (po - pe) / (1 - pe)


def krippendorff_nominal(pairs):
    """Krippendorff's alpha, nominal, two coders, no missing values."""
    if not pairs:
        return None
    values = Counter(x for p in pairs for x in p)
    n = 2 * len(pairs)
    expected = n * n - sum(v * v for v in values.values())
    disagreements = sum(a != b for a, b in pairs)
    return None if expected == 0 else 1 - (n - 1) * 2 * disagreements / expected


def binary(pairs):
    return [("pass" if a == "pass" else "not", "pass" if b == "pass" else "not") for a, b in pairs]


def auc(scored):
    """[(reference_is_defect, judge_score_for_defect)] -> ROC AUC (ties count half)."""
    pos = [s for d, s in scored if d and s is not None]
    neg = [s for d, s in scored if not d and s is not None]
    if not pos or not neg:
        return None
    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return wins / (len(pos) * len(neg))


def metrics(rows):
    pairs = [(r["ref"], r["judge"]) for r in rows]
    n = len(pairs)
    if not n:
        return {"n": 0}
    bp = binary(pairs)
    tp = sum(a == "not" and b == "not" for a, b in bp)   # defect, judge says defect
    fn = sum(a == "not" and b == "pass" for a, b in bp)  # defect missed
    fp = sum(a == "pass" and b == "not" for a, b in bp)
    tn = sum(a == "pass" and b == "pass" for a, b in bp)
    div = lambda x, y: x / y if y else None
    sens, spec = div(tp, tp + fn), div(tn, tn + fp)
    mcc_den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    po_bin = (tp + tn) / n
    # A constant judge that always gives the reference's majority pass/not label.
    majority = "pass" if sum(a == "pass" for a, _ in bp) * 2 >= n else "not"
    lazy = [(a, majority) for a, _ in bp]
    return {
        "n": n,
        "agreement": sum(a == b for a, b in pairs) / n,
        "kappa": kappa(pairs), "linear_kappa": linear_kappa(pairs), "quadratic_kappa": quadratic_kappa(pairs),
        "alpha": krippendorff_nominal(pairs), "ac1": ac1(pairs, LABELS),
        "binary_agreement": po_bin, "binary_kappa": nominal_kappa(bp), "binary_ac1": ac1(bp, ["pass", "not"]),
        "pabak": 2 * po_bin - 1, "binary_alpha": krippendorff_nominal(bp),
        "mcc": (tp * tn - fp * fn) / mcc_den if mcc_den else None,
        "sensitivity": sens, "specificity": spec,
        "balanced_accuracy": (sens + spec) / 2 if sens is not None and spec is not None else None,
        "precision": div(tp, tp + fp),
        "specific_agreement_defect": div(2 * tp, 2 * tp + fp + fn),
        "specific_agreement_pass": div(2 * tn, 2 * tn + fp + fn),
        "prevalence_index": (tn - tp) / n, "bias_index": (fp - fn) / n,
        "auc": auc([(r["ref"] != "pass", None if r["judge_p_pass"] is None else 1 - r["judge_p_pass"]) for r in rows]),
        "defects_reference": tp + fn, "defects_judge": tp + fp,
        "lazy_label": majority, "lazy_binary_agreement": sum(a == b for a, b in lazy) / n,
        "lazy_binary_ac1": ac1(lazy, ["pass", "not"]),
        "lazy_pabak": 2 * sum(a == b for a, b in lazy) / n - 1,
    }


CI_KEYS = ("kappa", "linear_kappa", "quadratic_kappa", "binary_kappa", "binary_ac1", "sensitivity",
           "specificity", "balanced_accuracy", "auc", "mcc")


def bootstrap(rows, fn, keys=None, seed=20261130):
    """fn(rows) -> dict of numbers; resample sections."""
    sections = sorted({r["section"] for r in rows})
    by = {s: [r for r in rows if r["section"] == s] for s in sections}
    rng = random.Random(seed)
    samples = [fn([r for s in rng.choices(sections, k=len(sections)) for r in by[s]]) for _ in range(BOOT)]
    ci = {}
    for key in keys or samples[0]:
        values = sorted(v[key] for v in samples if isinstance(v.get(key), (int, float)))
        if len(values) > BOOT * 0.5:
            ci[key] = [values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]]
    return ci


def strict(labels):
    return sum(x == "pass" for x in labels) / len(labels) if labels else None


def judge_minus_ref(rows):
    """Mean over section-versions of (judge strict score - reference strict score), per condition."""
    out = {}
    for cond in sorted({r["condition"] for r in rows}):
        groups = {}
        for r in rows:
            if r["condition"] == cond:
                groups.setdefault((r["section"], r["version"]), []).append(r)
        diffs = [strict([u["judge"] for u in g]) - strict([u["ref"] for u in g]) for g in groups.values()]
        out[cond] = sum(diffs) / len(diffs) if diffs else None
    return out


def judge_from_run(path: Path) -> dict:
    """(condition|None, packet_id, element_id) -> judge labels per side, from an evaluate run."""
    out = {}
    if not path.is_dir():
        raise SystemExit(f"judge run not found: {path}")
    for run_file in path.glob("cases/*/*/run.json"):
        run = json.loads(run_file.read_text(encoding="utf-8"))
        evaluation_id = (run.get("evaluation_origin") or {}).get("evaluation_id")
        if not evaluation_id:
            continue
        condition, sep, packet_id = evaluation_id.partition("--")
        if not sep:
            condition, packet_id = None, evaluation_id
        for file in run_file.parent.glob("04_evaluation/reconstruction/elements/*/judgment.json"):
            value = json.loads(file.read_text(encoding="utf-8"))
            out[(condition, packet_id, value["element_id"])] = {
                "completeness": {a["id"]: {"label": a["verdict"], "probabilities": a["probabilities"]}
                                 for a in value["source_assessments"]},
                "support": {a["id"]: {"label": a["verdict"], "probabilities": a["probabilities"]}
                            for a in value["candidate_assessments"]},
            }
    return out


# ---------- rows ----------

def author_unit(rec: dict, k: str) -> dict:
    """The author's labels for one unit, from either label.html file format.

    Format 2 (7 December, no commit): ``labels`` are the current labels; ``blind`` is the
    snapshot taken when Claude's labels were first shown for the section. Before that
    reveal every label is blind. A unit first labelled after the reveal has no blind label.
    The older format kept ``units[k] = {blind, final, chips, note}`` after a commit."""
    if "labels" in rec:
        final = rec["labels"].get(k)
        blind = (rec.get("blind") or {}).get(k) if rec.get("claude_seen_at") else final
        return {"blind": blind, "final": final}
    return rec.get("units", {}).get(k, {})


def author_complete(rec: dict, s: dict) -> bool:
    """A section counts once every unit of every version has a label (old format: once committed)."""
    if "labels" in rec:
        keys = [f"C|{v}|{p['id']}" for v in s["versions"] for p in s["passages"]]
        keys += [f"S|{v}|{x['id']}" for v, xs in s["versions"].items() for x in xs]
        return all(rec["labels"].get(k) for k in keys)
    return bool(rec.get("committed_at"))


def build_rows(public, key, claude, mine, overrides, reference):
    rows, missing = [], []
    for s in public["sections"]:
        rec = (mine or {}).get("sections", {}).get(s["uid"]) or {}
        if reference == "you" and not author_complete(rec, s):
            continue
        titles = {p["id"] for p in s["passages"] if p.get("title")}
        texts = {("C", p["id"]): p["text"] for p in s["passages"]}
        for letter, sentences in s["versions"].items():
            meta = key[s["uid"]]["versions"][letter]
            for x in sentences:
                texts[("S", letter, x["id"])] = x["text"]
            judge_labels = meta["judge"]
            source = overrides.get(meta["condition"], overrides.get("all"))
            if source is not None:
                k = key[s["uid"]]
                judge_labels = (source.get((meta["condition"], k["packet_id"], k["element_id"]))
                                or source.get((None, k["packet_id"], k["element_id"])))
                if judge_labels is None:
                    missing.append(f"{meta['condition']}--{k['packet_id']} {k['element_id']}")
                    continue
            units = [("C", p["id"]) for p in s["passages"]] + [("S", x["id"]) for x in sentences]
            for side, uid in units:
                j = judge_labels[SIDES[side]].get(uid)
                if not j:
                    continue
                u = author_unit(rec, f"{side}|{letter}|{uid}")
                c = ((claude.get(s["uid"], {}).get(letter, {}) or {}).get(SIDES[side], {}) or {}).get(uid) or {}
                row = {
                    "section": s["number"], "uid": s["uid"], "stratum": s["stratum"], "version": letter,
                    "condition": meta["condition"], "side": side, "unit": uid,
                    "title": side == "C" and uid in titles,
                    "you_blind": u.get("blind"), "you_final": u.get("final"),
                    "chips": "|".join(u.get("chips") or []), "note": u.get("note", ""),
                    "claude": c.get("label"), "claude_reason": c.get("reason", ""),
                    "judge": j.get("label"), "judge_p_pass": (j.get("probabilities") or {}).get("pass"),
                    "text": texts.get((side, uid)) if side == "C" else texts.get((side, letter, uid)),
                }
                row["ref"] = row["you_blind"] if reference == "you" else row["claude"]
                if row["ref"] in ORDINAL and row["judge"] in ORDINAL:
                    rows.append(row)
    return rows, missing


# Every passage counts, title lines included (author, 2 Dec: they are translated too).
SCOPES = {
    "completeness": lambda r: r["side"] == "C",
    "support": lambda r: r["side"] == "S",
}


def scope_entry(rs, reference):
    entry = {
        "reference_vs_judge": metrics(rs),
        "ci": bootstrap(rs, metrics, CI_KEYS),
        "confusion": {a: {b: sum(r["ref"] == a and r["judge"] == b for r in rs) for b in LABELS} for a in LABELS},
        "per_condition": {c: metrics([r for r in rs if r["condition"] == c]) for c in sorted({r["condition"] for r in rs})},
        "judge_minus_reference": judge_minus_ref(rs),
        "judge_minus_reference_ci": bootstrap(rs, judge_minus_ref),
        "label_shares": {"reference": Counter(r["ref"] for r in rs), "judge": Counter(r["judge"] for r in rs)},
    }
    m, ci = entry["reference_vs_judge"], entry["ci"]
    entry["rule"] = {k: {"threshold": t, "value": m.get(k), "ci": ci.get(k),
                         "met": m.get(k) is not None and m[k] >= t} for k, t in RULE.items()}
    if reference == "you":
        entry["you_final_vs_judge"] = metrics([dict(r, ref=r["you_final"]) for r in rs if r["you_final"]])
        entry["you_vs_claude"] = metrics([dict(r, judge=r["claude"], judge_p_pass=None) for r in rs if r["claude"]])
        entry["claude_vs_judge"] = metrics([dict(r, ref=r["claude"]) for r in rs if r["claude"]])
        entry["changed_after_reveal"] = sum(r["you_final"] != r["you_blind"] for r in rs)
        entry["changed_to_claude"] = sum(r["you_final"] != r["you_blind"] and r["you_final"] == r["claude"] for r in rs)
        entry["chips"] = Counter(c for r in rs if r["you_blind"] != "pass" for c in r["chips"].split("|") if c)
    return entry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reference", choices=("you", "claude"), default="you",
                        help="whose labels are the reference: your blind labels (default) or Claude's")
    parser.add_argument("--labels", default=str(HERE / "labels" / "labels.json"))
    parser.add_argument("--judge-run", action="append", default=[], metavar="CONDITION=RUN",
                        help="take the judge's labels for a condition from another evaluate run of the same "
                             "reconstructions; all=RUN for one run that holds every condition")
    parser.add_argument("--exclude-section", type=int, action="append", default=[], metavar="N",
                        help="leave a section out, e.g. 1 (the practice section the rules were agreed on)")
    parser.add_argument("--out", default=None, help="default: report/ (you) or report_claude/ (claude)")
    parser.add_argument("--pack", default="pack", help="pack folder in manual_judge_review/ (pack_heldout: the held-out check)")
    args = parser.parse_args()
    root = HERE.parent
    overrides = {c: judge_from_run((root / p).resolve()) for c, _, p in (i.partition("=") for i in args.judge_run)}
    pack = HERE / args.pack
    public = json.loads((pack / "sections.json").read_text(encoding="utf-8"))
    key = json.loads((pack / "key.json").read_text(encoding="utf-8"))["sections"]
    claude = json.loads((pack / "claude_labels.json").read_text(encoding="utf-8"))["sections"]
    mine = None
    if Path(args.labels).is_file():
        mine = json.loads(Path(args.labels).read_text(encoding="utf-8"))
        if mine.get("pack_id") != public["pack_id"]:
            print("warning: labels.json is for a different pack id")
    elif args.reference == "you":
        print(f"no labels at {args.labels}; label first, or use --reference claude")
        return 1

    rows, missing = build_rows(public, key, claude, mine, overrides, args.reference)
    rows = [r for r in rows if r["section"] not in args.exclude_section]
    if missing:
        print(f"warning: {len(missing)} section-versions not in the --judge-run run(s): " + ", ".join(missing[:10]))
    if not rows:
        print("no labelled units yet")
        return 1
    out = Path(args.out) if args.out else HERE / ("report" if args.reference == "you" else "report_claude")
    out.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with open(out / "units.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    with open(out / "disagreements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        w.writerows(r for r in rows if r["ref"] != r["judge"])

    result = {"reference": args.reference, "pack_id": public["pack_id"],
              "sections": len({r["section"] for r in rows}), "rule": RULE, "scopes": {}}
    for name, keep in SCOPES.items():
        rs = [r for r in rows if keep(r)]
        if rs:
            result["scopes"][name] = scope_entry(rs, args.reference)
    (out / "agreement.json").write_text(json.dumps(result, indent=1, default=dict), encoding="utf-8")
    (out / "report.html").write_text(render(result), encoding="utf-8")
    who = "your blind labels" if args.reference == "you" else "Claude's labels"
    print(f"{result['sections']} sections, {len(rows)} units, reference = {who} -> {out}")
    for name, e in result["scopes"].items():
        m, ci = e["reference_vs_judge"], e["ci"]
        print(f"{name:26s} n={m['n']:3d}  kappa {fmt(m['kappa'])} {ci_text(ci.get('kappa'))}  "
              f"pass-vs-not kappa {fmt(m['binary_kappa'])} {ci_text(ci.get('binary_kappa'))}  "
              f"sensitivity {fmt(m['sensitivity'])} {ci_text(ci.get('sensitivity'))}  "
              f"rule {'met' if all(x['met'] for x in e['rule'].values()) else 'not met'}")
    return 0


# ---------- HTML ----------

def fmt(x):
    return "–" if x is None else f"{x:.2f}"


def ci_text(ci):
    return "" if not ci else f"[{ci[0]:.2f}, {ci[1]:.2f}]"


ROWS = [
    ("units", "n", "number of units compared"),
    ("raw agreement", "agreement", "share of identical labels (3 labels)"),
    ("Cohen κ", "kappa", "3 labels, chance-corrected; every disagreement counts the same"),
    ("linear weighted κ", "linear_kappa", "pass–fail counts twice as much as pass–partial"),
    ("quadratic weighted κ", "quadratic_kappa", "pass–fail counts four times as much as pass–partial"),
    ("Krippendorff α", "alpha", "nominal, 3 labels; close to κ for two coders"),
    ("Gwet AC1", "ac1", "3 labels; rewards agreement on the common label"),
    ("pass vs not: agreement", "binary_agreement", ""),
    ("pass vs not: Cohen κ", "binary_kappa", "decision rule ≥ 0.61"),
    ("pass vs not: AC1", "binary_ac1", "see the do-nothing judge below"),
    ("pass vs not: PABAK", "pabak", "2 × agreement − 1"),
    ("pass vs not: MCC", "mcc", "correlation of the two pass/not labels"),
    ("sensitivity", "sensitivity", "defects caught: judge says not pass when the reference does (rule ≥ 0.70)"),
    ("specificity", "specificity", "passes kept: judge says pass when the reference does"),
    ("balanced accuracy", "balanced_accuracy", "mean of the two"),
    ("precision", "precision", "judge's not-pass labels that the reference agrees with"),
    ("specific agreement, defect", "specific_agreement_defect", "agreement on the not-pass class only"),
    ("specific agreement, pass", "specific_agreement_pass", "agreement on the pass class only"),
    ("prevalence index", "prevalence_index", "(both pass − both not) / n; far from 0 = imbalanced"),
    ("bias index", "bias_index", "(judge-only not − reference-only not) / n; > 0 = judge stricter"),
    ("AUC of P(pass)", "auc", "how well the judge's probability ranks reference defects above passes"),
]


def render(result):
    css = """
    :root{--bg:#fafaf9;--fg:#1c1917;--muted:#78716c;--card:#fff;--border:#e7e5e4;--good:#16a34a;--bad:#dc2626;--bar:#2563eb}
    @media (prefers-color-scheme:dark){:root{--bg:#0c0a09;--fg:#f5f5f4;--muted:#a8a29e;--card:#1c1917;--border:#292524;--bar:#60a5fa}}
    body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,sans-serif}
    main{max-width:1100px;margin:0 auto;padding:16px}
    h1{font-size:20px}h2{font-size:16px;margin-top:28px}
    .card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:14px;margin-top:10px;overflow-x:auto}
    table{border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{padding:4px 8px;border-top:1px solid var(--border);text-align:right}
    td:first-child,th:first-child{text-align:left}th{color:var(--muted);font-weight:600;font-size:12px}
    td.note{text-align:left;color:var(--muted);font-size:12px}
    .cm td{width:64px;text-align:center;border:1px solid var(--border)}.diag{background:color-mix(in srgb,var(--good) 30%,transparent)}
    .muted{color:var(--muted);font-size:12px}.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
    @media(max-width:800px){.two{grid-template-columns:1fr}}
    .met{color:var(--good);font-weight:600}.notmet{color:var(--bad);font-weight:600}
    """
    e = html.escape
    who = "your blind labels" if result["reference"] == "you" else "Claude's labels"
    parts = [f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
             f"<title>Judge agreement</title><style>{css}</style></head><body><main>"
             f"<h1>Judge agreement report</h1><p class='muted'>{result['sections']} sections. Reference: {e(who)}. "
             f"Intervals: 95% bootstrap over sections ({BOOT} resamples). Decision rule (pass vs not): "
             f"κ ≥ {RULE['binary_kappa']} and sensitivity ≥ {RULE['sensitivity']}.</p>"]
    titles = {"completeness": "Completeness", "support": "Support"}
    for name, s in result["scopes"].items():
        m, ci = s["reference_vs_judge"], s["ci"]
        rule = " · ".join(f"{k} {fmt(v['value'])} {ci_text(v['ci'])} "
                          f"<span class='{'met' if v['met'] else 'notmet'}'>{'met' if v['met'] else 'not met'}</span>"
                          for k, v in s["rule"].items())
        cm = s["confusion"]
        cm_html = ("<table class='cm'><tr><th>ref \\ judge</th>" + "".join(f"<th>{c}</th>" for c in LABELS) + "</tr>"
                   + "".join(f"<tr><th>{a}</th>" + "".join(f"<td class='{'diag' if a == b else ''}'>{cm[a][b]}</td>" for b in LABELS)
                             + "</tr>" for a in LABELS) + "</table>")
        table = "".join(f"<tr><td>{label}</td><td>{m.get(k) if k == 'n' else fmt(m.get(k))}</td><td>{ci_text(ci.get(k))}</td>"
                        f"<td class='note'>{e(note)}</td></tr>" for label, k, note in ROWS)
        lazy = (f"<p class='muted'>Do-nothing judge (always \"{m['lazy_label']}\", the reference's majority), same reference: "
                f"pass-vs-not agreement {fmt(m['lazy_binary_agreement'])}, AC1 {fmt(m['lazy_binary_ac1'])}, PABAK {fmt(m['lazy_pabak'])}, κ 0. "
                f"Reference defects {m['defects_reference']}, judge defects {m['defects_judge']}.</p>")
        per_cond = "".join(f"<tr><td>{e(c)}</td><td>{v['n']}</td><td>{fmt(v.get('kappa'))}</td><td>{fmt(v.get('binary_kappa'))}</td>"
                           f"<td>{fmt(v.get('sensitivity'))}</td><td>{fmt(v.get('specificity'))}</td>"
                           f"<td>{fmt(s['judge_minus_reference'].get(c))} {ci_text(s['judge_minus_reference_ci'].get(c))}</td></tr>"
                           for c, v in s["per_condition"].items())
        extra = ""
        if "you_vs_claude" in s:
            extra = ("<div class='card'><div class='muted'>Who agrees with whom (pass-vs-not κ, 3-label κ, n)</div><table>"
                     + "".join(f"<tr><td>{label}</td><td>{fmt(s[k].get('binary_kappa'))}</td><td>{fmt(s[k].get('kappa'))}</td><td>{s[k]['n']}</td></tr>"
                               for label, k in (("you (blind) vs judge", "reference_vs_judge"), ("you (final) vs judge", "you_final_vs_judge"),
                                                ("you vs Claude", "you_vs_claude"), ("Claude vs judge", "claude_vs_judge")))
                     + f"</table><p class='muted'>Changed after seeing Claude: {s['changed_after_reveal']} units, "
                       f"{s['changed_to_claude']} of them to Claude's label.</p></div>")
        parts.append(
            f"<h2>{e(titles[name])}</h2><p>{rule}</p><div class='two'><div class='card'>"
            f"<div class='muted'>Confusion matrix (rows: reference, columns: judge)</div>{cm_html}{lazy}</div>"
            f"<div class='card'><div class='muted'>Per configuration (judge − reference: strict score, mean per section-version; "
            f"positive = judge more lenient)</div><table><tr><th></th><th>n</th><th>κ</th><th>κ pass/not</th><th>sens.</th>"
            f"<th>spec.</th><th>judge − ref</th></tr>{per_cond}</table></div></div>"
            f"<div class='card'><table><tr><th>measure</th><th>value</th><th>95% CI</th><th></th></tr>{table}</table></div>{extra}")
    parts.append("</main></body></html>")
    return "".join(parts)


if __name__ == "__main__":
    raise SystemExit(main())
