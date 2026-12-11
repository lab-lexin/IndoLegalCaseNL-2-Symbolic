"""🛑 Checks raised while compiling trees into SPO records, before SR assembly.

They run when the compiler meets the structure. A failure empties only the unit
being compiled (🔧 ``unit_dropped``, see ``translation/compile/trees_to_spo.py``);
for example ``empty_conjunction_branch``: an AND member that is a node without
edges, so it yields no statement to combine.
"""

from __future__ import annotations

import math
from typing import Any

from spo_legal.checks.fields import readable_id, record, string
from spo_legal.checks.policy import require


def require_nonempty_group(members: list[str], path: str) -> None:
    require(bool(members), "empty_compiled_group", path)


def require_nonempty_branches(operator: str, branches: list[list[str]], path: str) -> None:
    """A node without edges inside AND/OR yields no statements to combine."""
    for index, branch in enumerate(branches):
        require(bool(branch), "empty_conjunction_branch", f"{path}.{operator}[{index}]")


def require_acyclic_root(identifier: str, active: set[str]) -> None:
    require(identifier not in active, "cyclic_content_reference", f"$.trees.{identifier}")


def check_statement_endpoints(statement: dict, path: str) -> None:
    """Subject/predicate syntax and an ID, number, null or explicit ``{value}`` target."""
    triple = statement["spo"]
    readable_id(triple[0], path + ".spo[0]")
    string(triple[1], path + ".spo[1]")
    value = triple[2]
    if isinstance(value, str):
        readable_id(value, path + ".spo[2]")
    elif value is not None and not isinstance(value, dict):
        require(type(value) in (int, float), "expected_id_number_value_or_null",
                path + ".spo[2]", record_id=statement["id"])
        require(type(value) is int or math.isfinite(value), "nonfinite_number",
                path + ".spo[2]", record_id=statement["id"])
    if isinstance(value, dict):
        check_literal_value(value, path + ".spo[2]")


def check_literal_value(value: Any, path: str) -> None:
    record(value, {"value"}, set(), path)
    string(value["value"], path + ".value")
