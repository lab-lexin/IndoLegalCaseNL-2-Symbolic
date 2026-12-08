"""Judge every test100 experiment with SubQ Snap 1.3 using the repo's v14.3 questions.

For each experiment it reads the case list of the Decider v14.3 judge config
(configs/experiments/evaluation/<prefix>-test100-decider-v14-3_inputs.json: the same
pair files), builds the same requests (questions.compile_questions: one request per
element) and sends them to SubQ's Decisions endpoint. Verdict = returned `choice`.
Raw answers: work/judge_subq/<prefix>-test100-subq-snap13/answers/<evaluation_id>/<element>.json
(an existing answer is reused, so a rerun resumes). Labels in the evaluate runner's
record shape: .../evaluation_records.json. Run from the repo root:
  python -B -X utf8 subq_full.py <prefix> [<prefix> ...]
"""
import json, random, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from spo_legal.evaluation.jev.questions import compile_questions, QUESTION_VERSION, question_resources

MODEL, URL, LABELS = "subq-snap-1.3", "https://api.subq.ai/v1/systemone", ("pass", "partial", "fail")
CFG = ROOT / "configs" / "experiments" / "evaluation"
OUT = ROOT / "work" / "judge_subq"
KEY = next(l.split("=", 1)[1].strip().strip('"').strip("'")
           for l in (ROOT / ".env.local").read_text(encoding="utf-8").splitlines() if l.startswith("SUBQ_API_KEY="))
lock = Lock()


def call(body, tries=6):
    data = json.dumps({"model": MODEL, **body}, ensure_ascii=False).encode("utf-8")
    for n in range(tries):
        req = Request(URL, data=data, method="POST", headers={
            "Authorization": "Bearer " + KEY, "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with urlopen(req, timeout=600) as r:
                return json.loads(r.read().decode("utf-8"))
        except HTTPError as e:
            text = e.read().decode("utf-8", "replace")[:300]
            if e.code in (429, 500, 502, 503, 529) and n < tries - 1:
                time.sleep(min(60, 2 ** n * 2) + random.random() * 2); continue
            raise RuntimeError(f"HTTP {e.code}: {text}") from None
        except (URLError, TimeoutError, ConnectionError, OSError) as e:
            if n < tries - 1:
                time.sleep(min(60, 2 ** n * 2)); continue
            raise RuntimeError(f"network: {e}") from None


def judge_element(task):
    folder, payload, mapping = task
    eid = mapping[0]["element_id"]; f = folder / f"{eid}.json"
    if f.is_file():
        resp = json.loads(f.read_text(encoding="utf-8"))
    else:
        resp = call(payload)
        if resp.get("model") != MODEL:
            raise RuntimeError(f"unexpected model {resp.get('model')}")
        f.write_text(json.dumps(resp, ensure_ascii=False, indent=1), encoding="utf-8")
    el = {"element_id": eid, "source_assessments": [], "candidate_assessments": []}
    for m in mapping:
        a = resp["answers"][m["question_id"]]
        if a.get("choice") not in LABELS or set(a.get("probabilities", {})) != set(LABELS):
            raise RuntimeError(f"bad answer {m['question_id']}: {a}")
        el[m["assessment_key"]].append({"id": m["unit_id"], "verdict": a["choice"],
                                        "probabilities": a["probabilities"], "confidence": a.get("confidence")})
    el["unit_summary"] = {"source": {"counts": dict(Counter(x["verdict"] for x in el["source_assessments"]))},
                          "candidate": {"counts": dict(Counter(x["verdict"] for x in el["candidate_assessments"]))}}
    return el, (resp.get("usage") or {}).get("input_tokens") or 0


def run(prefix, workers=8):
    out = OUT / f"{prefix}-test100-subq-snap13"
    entries = json.loads((CFG / f"{prefix}-test100-decider-v14-3_inputs.json").read_text(encoding="utf-8"))["entries"]
    tasks, case_of = [], []
    for e in entries:
        pairs = json.loads((ROOT / e["pair_file"]).read_text(encoding="utf-8"))["elements"]
        folder = out / "answers" / e["evaluation_id"]; folder.mkdir(parents=True, exist_ok=True)
        for payload, mapping in compile_questions(pairs)[0]:
            tasks.append((folder, payload, mapping)); case_of.append(e["evaluation_id"])
    t0 = time.monotonic(); results = {}
    def safe(i):
        try: return i, judge_element(tasks[i]), None
        except Exception as ex: return i, None, str(ex)
    with ThreadPoolExecutor(workers) as ex:
        for i, res, err in ex.map(safe, range(len(tasks))):
            results[i] = (res, err)
    cases, tokens, failed = {}, 0, []
    for i, (res, err) in results.items():
        c = cases.setdefault(case_of[i], {"evaluation_id": case_of[i], "status": "completed", "elements": []})
        if err:
            c["status"] = "failed"; failed.append(f"{case_of[i]} {tasks[i][2][0]['element_id']}: {err}")
        else:
            c["elements"].append(res[0]); tokens += res[1]
    records = {"judge": MODEL, "endpoint": URL, "question_version": QUESTION_VERSION,
               "template_hash": question_resources()[2], "source_inputs": f"{prefix}-test100-decider-v14-3_inputs.json",
               "input_tokens_this_run": tokens, "cases": list(cases.values())}
    (out / "evaluation_records.json").write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    n_ok = sum(c["status"] == "completed" for c in cases.values())
    print(f"{prefix}: {n_ok}/{len(cases)} cases, {len(tasks)} requests, {tokens:,} new input tokens, "
          f"{time.monotonic() - t0:.0f}s" + (f"; {len(failed)} failed elements, e.g. {failed[0]}" if failed else ""), flush=True)


if __name__ == "__main__":
    print(f"questions v{QUESTION_VERSION} hash {question_resources()[2][:12]}, model {MODEL}", flush=True)
    for p in sys.argv[1:]:
        run(p)
