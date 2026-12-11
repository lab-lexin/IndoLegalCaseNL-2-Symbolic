"""Run one case: ``execute`` in ``run.py``; its phases live in the sibling modules."""

from spo_legal.execution.results import RunResult
from spo_legal.execution.runners.case.run import execute

__all__ = ["RunResult", "execute"]
