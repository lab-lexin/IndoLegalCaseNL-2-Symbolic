"""Read the configured location of the indo-law XML corpus."""

from __future__ import annotations

import json
from pathlib import Path

from .paths import PROJECT_ROOT

CORPUS_CONFIG = PROJECT_ROOT / "configs/data/corpus.json"


def corpus_root(config: Path = CORPUS_CONFIG) -> Path:
    """Return the corpus folder; a relative root is read from the project root."""
    settings = json.loads(Path(config).read_text(encoding="utf-8"))
    root = Path(settings["root"])
    return (root if root.is_absolute() else PROJECT_ROOT / root).resolve()
