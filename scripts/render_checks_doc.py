"""Regenerate docs/CHECKS.md from spo_legal/checks/catalog.py, verified against the source.

The catalog says what each check means; the source says which codes exist. This
script reads the check modules with ``ast`` (nothing is run) and refuses to write
the page when a code raised in a step's modules is missing from that step in the
catalog, or a catalog code is raised nowhere.

Usage: python -X utf8 scripts/render_checks_doc.py
"""

from __future__ import annotations

import ast
import importlib.util
import sys
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT / "spo_legal/checks"
OUTPUT = PROJECT / "docs/CHECKS.md"
RAISING = {"require", "repair", "diagnose", "ContractError", "InputError", "fail"}

spec = importlib.util.spec_from_file_location("catalog", ROOT / "catalog.py")
catalog = importlib.util.module_from_spec(spec)
sys.modules["catalog"] = catalog  # dataclasses look the module up while decorating
spec.loader.exec_module(catalog)

KIND = {
    catalog.STRUCTURAL: "🛑 stop",
    catalog.DROP: "🔧 drop unit/entry",
    catalog.REPAIR: "🔧 repair",
    catalog.DIAGNOSTIC: "📝 diagnostic",
}


def _loop_names(tree: ast.AST, call: ast.Call, argument: ast.expr) -> list[str]:
    """Constant values of ``for name in (...)`` around a call using ``name``."""
    if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
        return [argument.value]
    if isinstance(argument, ast.Name):
        for loop in ast.walk(tree):
            if (isinstance(loop, ast.For) and isinstance(loop.target, ast.Name)
                    and loop.target.id == argument.id
                    and isinstance(loop.iter, (ast.Tuple, ast.List))
                    and loop.lineno <= call.lineno <= loop.end_lineno):
                return [item.value for item in loop.iter.elts if isinstance(item, ast.Constant)]
    return []


def raised_codes(module: str) -> dict[str, set[str]]:
    """Check codes a module raises, with the calls that raise them."""
    tree = ast.parse((ROOT / module).read_text(encoding="utf-8"))
    found: dict[str, set[str]] = defaultdict(set)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = (node.func.id if isinstance(node.func, ast.Name)
                    else getattr(node.func, "attr", None))
            if name == "skip_check" and node.args:
                for code in _loop_names(tree, node, node.args[0]):
                    found[code].add("skip_check")
            elif name in RAISING:
                for argument in node.args:
                    if (isinstance(argument, ast.Constant) and isinstance(argument.value, str)
                            and argument.value and not argument.value.startswith("$")):
                        found[argument.value].add(name)
                        break
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if (isinstance(key, ast.Constant) and key.value == "code"
                        and isinstance(value, ast.Constant) and isinstance(value.value, str)):
                    found[value.value].add("error record")
    return found


def verify() -> list[str]:
    problems = []
    for step in catalog.STEPS:
        raised = {}
        for module in step.modules:
            raised.update(raised_codes(module))
        listed = {check.code for check in step.checks}
        for code in sorted(set(raised) - listed):
            problems.append(f"{step.name}: `{code}` is raised in {step.modules} but not catalogued")
        for check in step.checks:
            if check.raised_by_name and check.code not in raised:
                problems.append(f"{step.name}: `{check.code}` is catalogued but raised nowhere")
    return problems


def link(module: str) -> str:
    return f"[`{module}`](../spo_legal/checks/{module})"


def other_modules() -> list[str]:
    covered = {module for step in catalog.STEPS for module in step.modules}
    skip = {"__init__.py", "catalog.py", "policy.py", "reports.py", "outcome.py",
            "examples.py", "final_sr/verdict.py"}
    return [path.relative_to(ROOT).as_posix() for path in sorted(ROOT.rglob("*.py"))
            if path.relative_to(ROOT).as_posix() not in covered | skip
            and "__init__" not in path.name]


def render() -> str:
    out = [
        "# Checks",
        "",
        "Every translation check, by step: what it means, a real or typical example, and",
        "what happens when it fails. Generated from [`spo_legal/checks/catalog.py`]"
        "(../spo_legal/checks/catalog.py), verified against the code. Regenerate with",
        "`python -X utf8 scripts/render_checks_doc.py`.",
        "",
        "## The kinds of check",
        "",
        "| Kind | Call in the code | Observe mode (default) | Strict mode (debugging) |",
        "| --- | --- | --- | --- |",
        "| 🛑 stop | `require` | the step stops, later steps are `blocked`; at the final SR the SR "
        "is kept as a candidate | same |",
        "| 🔧 drop unit/entry | `require` inside a unit, then `repair_failure` | only that unit or "
        "dictionary entry is removed; the rest continues | the step stops |",
        "| 🔧 repair | `repair` | code fixes the data exactly and records what it did | the step stops |",
        "| 📝 diagnostic | `diagnose` | nothing changes; the finding is recorded | the step stops |",
        "| not checked | `skip_check` | recorded: the check's input was unavailable | same |",
        "",
        "A repair *changes* what the next step receives; a diagnostic never changes anything.",
        "Each step's `validation.json` lists its `errors` (🛑), `repairs` (🔧), `diagnostics`",
        "(📝) and `skipped_checks`, and a `status`: `passed`, `passed_with_findings`, `failed`,",
        "`blocked`, `skipped` or, for an invalid graph, `graph_invalid`.",
        "",
        "Repairs and diagnostics never reject an SR. Only the final-SR verdict does. Meaning",
        "(omissions, wrong roles, merged referents) is judged by the evaluation, after",
        "reconstruction.",
        "",
        "## Outcomes",
        "",
        "| Outcome | When | Reconstructed and judged |",
        "| --- | --- | --- |",
        "| `succeeded` | a valid SR, no repairs or diagnostics | yes |",
        "| `succeeded_with_findings` | a valid SR; `translation_report` counts `repair_count` and "
        "`diagnostic_count` | yes |",
        "| `failed_no_sr` | a 🛑 stopped a step (or generation failed) before an SR existed | no |",
        "| `failed_final_sr` | the final-SR verdict failed; `05_final/candidate.json` | no |",
        "| `accepted_after_correction` | a0 with the optional LLM reference correction enabled | yes |",
        "",
        "## Which steps each configuration runs",
        "",
        "| Configuration | Steps, in order |",
        "| --- | --- |",
    ]
    for name, steps in catalog.FLOWS.items():
        out.append(f"| {name} | {' → '.join(steps)} |")
    out += [
        "",
        "Combined calls run the checks of both steps one after the other: Entities+References",
        "(a2, extra-a5) runs Entities then References; a2's Unpack+Labels runs Unpack then",
        "Labels. The same step's checks are identical in every configuration that uses it.",
        "",
        "## Checks by step",
        "",
    ]
    for number, step in enumerate(catalog.STEPS):
        out += [f"### {number}. {step.name}", "",
                f"**Saved stage:** {step.stages} · **Used by:** {step.used_by} · "
                f"**Code:** {', '.join(link(module) for module in step.modules)}", "",
                f"**Read top to bottom:** {step.reads}", ""]
        if not step.checks:
            out += ["No checks of its own beyond the shared field checks.", ""]
            continue
        out += ["| Code | Kind | What it means (example) | What happens |",
                "| --- | --- | --- | --- |"]
        for check in step.checks:
            out.append(f"| `{check.code}` | {KIND[check.kind]} | {check.means} | "
                       f"{check.effect or '—'} |")
        out.append("")
    out += ["## Other checks", "",
            "Outside translation: the optional a0 reference correction, the judge's inputs and",
            "responses, and the stream-guard settings. Each module's docstring explains it.", "",
            "| Module | Codes |", "| --- | --- |"]
    for module in other_modules():
        codes = sorted(raised_codes(module))
        if codes:
            out.append(f"| {link(module)} | {', '.join(f'`{code}`' for code in codes)} |")
    out.append("")
    return "\n".join(out)


def main() -> int:
    problems = verify()
    if problems:
        print("catalog and code disagree:", *problems, sep="\n  ")
        return 1
    OUTPUT.write_text(render(), encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(PROJECT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
