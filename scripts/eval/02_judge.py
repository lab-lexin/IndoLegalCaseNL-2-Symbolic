"""Step 2: judge every reconstruction with SubQ Snap 1.3, prompt v14.3 (paid).

  python scripts/eval/02_judge.py [condition ...]      e.g. Q9-a0 or rq2-q9b-a0

Per condition, from runs/evaluation/<prefix>-test100-recon-deepinfra into
runs/evaluation/<prefix>-test100-subq-snap13/:

  pairs/<packet_id>.json                  the judge input: each element's source passages
                                          and reconstruction sentences
  answers/<packet_id>/<element>.json      SubQ's raw answer, one request per element
  evaluation_records.json                 the labels per case and element
  summary.json                            counts, labels and tokens

An answer already on disk is reused, so the same command resumes. A folder whose
records are complete makes no call. Existing pair files must equal a rebuild.
"""

from __future__ import annotations

import json
import random
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from _common import (PROJECT_ROOT, RUNS, SETTINGS, build_pairs, finish, judge_id, read_json, recon_id,
                     relative, run_finished, secret, selected, write_json)
from spo_legal.evaluation.jev.questions import QUESTION_VERSION, compile_questions, question_resources

JUDGE = read_json(SETTINGS / "judge.json")   # judge() switches to the condition's own judge config, if it names one
LABELS = tuple(JUDGE["labels"])


def check_questions() -> None:
    template_hash = question_resources()[2]
    if (QUESTION_VERSION, template_hash) != (JUDGE["question_version"], JUDGE["template_hash"]):
        raise SystemExit(f"The judge questions in the code (v{QUESTION_VERSION}, {template_hash[:12]}) are not "
                         f"the ones in configs/evaluation/judge.json (v{JUDGE['question_version']}, "
                         f"{JUDGE['template_hash'][:12]}).")


def build_all(recon) -> dict:
    """packet_id -> pairs, for every completed case of the reconstruction run, in its order."""
    summary = read_json(recon / "summary.json")
    listed = {item["packet_id"]: item for item in read_json(recon / "packets.json")["entries"]}
    result = {}
    for row in summary["cases"]:
        case = recon / row["run_path"] if row.get("run_path") else None
        if row.get("status") != "completed" or case is None or not (case / "run.json").is_file():
            continue
        own = case / "01_inputs" / "packet.json"
        packet_file = own if own.is_file() else PROJECT_ROOT / listed[row["packet_id"]]["packet_file"]
        pairs = build_pairs(case, packet_file)
        if pairs is not None:
            result[row["packet_id"]] = pairs
    return result


def write_pairs(out, built: dict) -> None:
    for packet_id, pairs in built.items():
        path = out / "pairs" / f"{packet_id}.json"
        if path.is_file():
            if read_json(path) != pairs:
                raise SystemExit(f"{relative(path)} differs from a rebuild from the reconstruction run")
        else:
            write_json(path, pairs, indent=1)


def call(payload: dict, key: str) -> dict:
    data = json.dumps({"model": JUDGE["model"], **payload, **JUDGE.get("request", {})}, ensure_ascii=False).encode("utf-8")
    tries = JUDGE["max_attempts"]
    for n in range(tries):
        request = Request(JUDGE["endpoint"], data=data, method="POST", headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with urlopen(request, timeout=JUDGE["request_timeout_seconds"]) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            text = error.read().decode("utf-8", "replace")[:300]
            if error.code in (429, 500, 502, 503, 529) and n < tries - 1:
                time.sleep(min(60, 2 ** n * 2) + random.random() * 2)
                continue
            raise RuntimeError(f"HTTP {error.code}: {text}") from None
        except (URLError, TimeoutError, ConnectionError, OSError) as error:
            if n < tries - 1:
                time.sleep(min(60, 2 ** n * 2))
                continue
            raise RuntimeError(f"network: {error}") from None


def judge_element(task, key):
    folder, payload, mapping = task
    element_id = mapping[0]["element_id"]
    path = folder / f"{element_id}.json"
    if path.is_file():
        response = read_json(path)
    else:
        response = call(payload, key)
        if response.get("model") != JUDGE["model"]:
            raise RuntimeError(f"unexpected model {response.get('model')}")
        write_json(path, response, indent=1)
    element = {"element_id": element_id, "source_assessments": [], "candidate_assessments": []}
    for item in mapping:
        answer = (response.get("answers") or {}).get(item["question_id"])
        if answer is None:
            raise RuntimeError(f"{relative(path)} has no answer to {item['question_id']}")
        if answer.get("choice") not in LABELS or set(answer.get("probabilities", {})) != set(LABELS):
            raise RuntimeError(f"bad answer {item['question_id']}: {answer}")
        element[item["assessment_key"]].append({"id": item["unit_id"], "verdict": answer["choice"],
                                                "probabilities": answer["probabilities"],
                                                "confidence": answer.get("confidence")})
    element["unit_summary"] = {
        side: {"counts": dict(Counter(x["verdict"] for x in element[f"{side}_assessments"]))}
        for side in ("source", "candidate")}
    return element, (response.get("usage") or {}).get("input_tokens") or 0


def records_complete(out, built: dict) -> bool:
    path = out / "evaluation_records.json"
    if not path.is_file():
        return False
    cases = read_json(path)["cases"]
    return (all(case["status"] == "completed" for case in cases)
            and [case["evaluation_id"] for case in cases] == list(built))


def write_summary(out, recon) -> dict:
    """Counts, labels and tokens, from the records and the answer files."""
    records = read_json(out / "evaluation_records.json")
    labels = {side: Counter() for side in ("source", "candidate")}
    for case in records["cases"]:
        for element in case["elements"]:
            for side in labels:
                labels[side].update(element["unit_summary"][side]["counts"])
    answers = sorted((out / "answers").glob("*/*.json"))
    usage = Counter()
    for path in answers:
        used = read_json(path).get("usage") or {}
        usage.update({"input_tokens": used.get("input_tokens") or 0, "output_tokens": used.get("output_tokens") or 0})
    failed = [case["evaluation_id"] for case in records["cases"] if case["status"] != "completed"]
    summary = {
        "format_version": 1,
        "status": "failed" if failed else "completed",
        "judge": records["judge"], "endpoint": records["endpoint"],
        "question_version": records["question_version"], "template_hash": records["template_hash"],
        "reconstruction_run": relative(recon),
        "cases": len(records["cases"]),
        "completed": len(records["cases"]) - len(failed),
        "failed_cases": failed,
        "elements": sum(len(case["elements"]) for case in records["cases"]),
        "labels": {side: {label: labels[side].get(label, 0) for label in LABELS} for side in labels},
        "usage": {"requests": len(answers), "input_tokens": usage["input_tokens"],
                  "output_tokens": usage["output_tokens"]},
    }
    write_json(out / "summary.json", summary)
    return summary


def judge(condition: dict) -> bool:
    global JUDGE
    JUDGE = read_json(SETTINGS / condition.get("judge", "judge.json"))
    check_questions()
    recon = RUNS / recon_id(condition)
    out = RUNS / judge_id(condition)
    if not run_finished(recon):
        print(f"[{condition['code']}] {relative(recon)} is not finished: run 01_reconstruct.py first")
        return False
    built = build_all(recon)
    write_pairs(out, built)
    print(f"[{condition['code']}] {relative(recon)} -> {relative(out)}: {len(built)} cases, judge {JUDGE['model']}")
    tasks, case_of = [], []
    for packet_id, pairs in built.items():
        folder = out / "answers" / packet_id
        for payload, mapping in compile_questions(pairs["elements"])[0]:
            tasks.append((folder, payload, mapping))
            case_of.append(packet_id)
    missing = sum(not (folder / f"{mapping[0]['element_id']}.json").is_file() for folder, _, mapping in tasks)
    if not missing and records_complete(out, built):
        # Done: the saved labels must come out again from the questions and the answers.
        saved = read_json(out / "evaluation_records.json")["cases"]
        again = {packet_id: [] for packet_id in built}
        for i, task in enumerate(tasks):
            again[case_of[i]].append(judge_element(task, "")[0])
        if [case["elements"] for case in saved] != list(again.values()):
            raise SystemExit(f"{relative(out)}/evaluation_records.json does not follow from its answers")
        summary = write_summary(out, recon)
        print(f"  already done: {summary['usage']['requests']} answers, the records follow from them")
        return True
    for folder, _, _ in tasks:
        folder.mkdir(parents=True, exist_ok=True)
    key = secret(JUDGE["api_key_env"]) if missing else ""
    if missing and not key:
        print(f"  {missing} of {len(tasks)} requests to send, but {JUDGE['api_key_env']} is not set "
              "(environment or .env.local)")
        return False
    print(f"  {len(tasks)} requests, {missing} to send", flush=True)

    def safe(i):
        try:
            return judge_element(tasks[i], key), None
        except Exception as error:   # one bad element must not stop the others
            return None, str(error)

    started = time.monotonic()
    with ThreadPoolExecutor(JUDGE["concurrency"]) as pool:
        results = list(pool.map(safe, range(len(tasks))))
    cases = {packet_id: {"evaluation_id": packet_id, "status": "completed", "elements": []} for packet_id in built}
    new_tokens, errors = 0, []
    for i, (result, error) in enumerate(results):
        case = cases[case_of[i]]
        if error:
            case["status"] = "failed"
            errors.append(f"{case_of[i]} {tasks[i][2][0]['element_id']}: {error}")
        else:
            case["elements"].append(result[0])
            new_tokens += result[1]
    write_json(out / "evaluation_records.json", {
        "judge": JUDGE["model"], "endpoint": JUDGE["endpoint"], "question_version": QUESTION_VERSION,
        "template_hash": question_resources()[2], "source_inputs": "pairs/",
        "input_tokens_this_run": new_tokens, "cases": list(cases.values())}, indent=1)
    summary = write_summary(out, recon)
    print(f"  {summary['completed']}/{summary['cases']} cases, {new_tokens:,} new input tokens, "
          f"{time.monotonic() - started:.0f}s" + (f"; {len(errors)} failed elements, e.g. {errors[0]}" if errors else ""))
    return not errors


def main(argv: list[str]) -> int:
    check_questions()
    print(f"judge questions v{QUESTION_VERSION}")
    done = [judge(condition) for condition in selected(argv)]
    return 0 if all(done) else 1


if __name__ == "__main__":
    finish(main(sys.argv[1:]))
