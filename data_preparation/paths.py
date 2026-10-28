"""Resolve retained artifact references after the preparation-folder reorganization."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RELOCATIONS = (
    (
        "data/indo-law-cleaned/codex-luna-sectionizer",
        "data_preparation/codex_luna_sectionizer",
    ),
    (
        "data/indo-law-cleaned/outputs/01_xml_audit",
        "data_preparation/outputs/xml_audit",
    ),
    ("data/sources", "deprecated/data/sources"),
)


def resolve_project_path(value: str | Path, project_root: Path = PROJECT_ROOT) -> Path:
    """Keep existing paths authoritative; map only missing known historical locations."""
    root = project_root.resolve()
    path = (root / value).resolve()
    if path.exists() or not path.is_relative_to(root):
        return path
    relative = path.relative_to(root)
    for old, new in RELOCATIONS:
        previous = Path(old)
        if relative.is_relative_to(previous):
            return (root / new / relative.relative_to(previous)).resolve()
    return path
