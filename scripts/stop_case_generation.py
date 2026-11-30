"""Request a terminal manual stop for one recorded, active streaming attempt."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from spo_legal.artifacts.layout import stage_directory
from spo_legal.execution.resume import attempts
from spo_legal.storage import atomic_json


def active_attempt(batch: Path, case_id: str) -> tuple[Path, dict]:
    history = attempts(batch / "cases" / case_id)
    inactive = f"No active recorded stream for {case_id}."
    if not history:
        raise ValueError(inactive)
    run, state = history[-1]
    if state.get("status") != "running" or not state.get("stage"):
        raise ValueError(inactive)
    stage = run / stage_directory(state["stage"]) / "transport"
    current = json.loads((stage / "progress.json").read_text(encoding="utf-8"))
    attempt = current.get("attempt")
    if current.get("status") != "generating" or type(attempt) is not int or attempt < 1:
        raise ValueError(inactive)
    directory = stage / "attempts" / f"{attempt:02d}"
    details = json.loads((directory / "progress.json").read_text(encoding="utf-8"))
    if details.get("status") != "generating" or details.get("attempt") != attempt:
        raise ValueError(inactive)
    if not details.get("manual_stop_supported") or not details.get("effective_request_sha256"):
        raise ValueError("This running stream does not advertise manual stop support.")
    return directory, details


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True, help="Batch directory containing cases/.")
    parser.add_argument("--case", required=True, help="Case folder name, such as c0074.")
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"c[0-9]+", args.case) or not args.reason.strip():
        parser.error("Provide a case folder such as c0074 and a non-empty reason.")
    try:
        directory, details = active_attempt(args.run_dir, args.case)
        request = directory / "stop_request.json"
        if request.exists():
            raise ValueError(f"A stop has already been requested in {directory}.")
        atomic_json(request, {
            "case": args.case,
            "attempt": details["attempt"],
            "effective_request_sha256": details["effective_request_sha256"],
            "requested_at": datetime.now(timezone.utc).isoformat(),
            "reason": args.reason.strip(),
        })
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Stop requested for {args.case} attempt {details['attempt']}.")
    print(f"Watch {directory / 'progress.json'} for manual_generation_stop.")


if __name__ == "__main__":
    main()
