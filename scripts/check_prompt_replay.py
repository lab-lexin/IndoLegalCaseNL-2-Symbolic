"""Check that today's code builds the same model requests the saved runs sent.

For every case of the given run folders, each recorded call is built again from
what the run saved: the packet for the single-call workflows (a0, a1), the call's
own ``input.json`` for every staged call. The rebuilt system text, user text and
response schema are compared byte for byte with the saved ``system.txt``,
``user.txt`` and ``request.json``. It makes no model call and writes nothing.

    python scripts/check_prompt_replay.py runs/evaluation/<run> [<run> ...]

Exit code 0 when every call matches, 1 otherwise.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from spo_legal.inputs.prepared import select_prepared_input  # noqa: E402
from spo_legal.translation.registry import get_translation_workflow  # noqa: E402
from spo_legal.translation.stages import SECTION_UNPACKING_PREFIX  # noqa: E402
from spo_legal.translation.steps.section_unpacking import SECTION_UNPACKING_STEP  # noqa: E402


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def saved_schema(request: dict):
    response_format = request.get("response_format") or {}
    return (response_format.get("json_schema") or {}).get("schema")


def check_call(workflow, stage: str, attempt: Path, record: dict, packet: dict) -> list[str]:
    folder = attempt / record["directory"]
    if stage.startswith(SECTION_UNPACKING_PREFIX):
        step = SECTION_UNPACKING_STEP
    else:
        step = next(item for item in workflow.steps if item.stage == stage)
    # Single-call workflows read the whole prepared selection; staged calls their view.
    view = (select_prepared_input(packet) if len(workflow.steps) == 1
            else read_json(folder / "input.json"))
    prompt = step.prompt(view, folder=workflow.prompt_folder, style=record["prompt_style"])
    problems = []
    if prompt.instructions.encode("utf-8") != (folder / "system.txt").read_bytes():
        problems.append("system")
    if prompt.user_payload.encode("utf-8") != (folder / "user.txt").read_bytes():
        problems.append("user")
    request = folder / "request.json"
    if request.is_file():
        schema = saved_schema(read_json(request))
        if schema is not None and schema != prompt.response_schema:
            problems.append("schema")
    if prompt.version != record.get("version"):
        problems.append(f"version {record.get('version')}->{prompt.version}")
    return problems


def check_run(run: Path) -> tuple[Counter, list[str]]:
    counts, failures = Counter(), []
    summary = read_json(run / "summary.json")
    for case in summary["cases"]:
        attempt = run / case["run_path"]
        if not (attempt / "run.json").is_file():
            continue
        saved = read_json(attempt / "run.json")
        workflow = get_translation_workflow(saved["translation_system"])
        packet = read_json(attempt / "01_inputs/packet.json")
        for stage, record in (saved.get("prompts") or {}).items():
            if not (attempt / record["directory"] / "system.txt").is_file():
                counts["not_sent"] += 1
                continue
            problems = check_call(workflow, stage, attempt, record, packet)
            counts["mismatch" if problems else "same"] += 1
            if problems:
                failures.append(f"{case['case_label']} {stage}: {', '.join(problems)}")
    return counts, failures


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    bad = False
    for name in argv:
        run = Path(name).resolve()
        counts, failures = check_run(run)
        print(f"{run.name}: {counts['same']} calls same, {counts['mismatch']} differ"
              + (f", {counts['not_sent']} recorded but not sent" if counts["not_sent"] else ""))
        for line in failures[:10]:
            print("   ", line)
        bad = bad or bool(failures)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
