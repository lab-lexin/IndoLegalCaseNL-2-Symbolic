"""Load a batch's authenticated builder code without replacing workspace files."""

from __future__ import annotations

import argparse
import builtins
import hashlib
import io
import json
import sys
from pathlib import Path
from types import ModuleType
from zipfile import BadZipFile, ZipFile


VERSION = "1.4"
EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = EXPERIMENT_ROOT.parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from data_preparation.paths import resolve_project_path

SCRIPT_ROOT = EXPERIMENT_ROOT.relative_to(PROJECT_ROOT).as_posix() + "/scripts"
LEGACY_SCRIPT_ROOT = "data/indo-law-cleaned/codex-luna-sectionizer/scripts"
SCHEMA_FILES = {
    # Historical archives retain their original member names and imports.
    "spo_legal.schema": "spo_legal/schema.py",
    "spo_legal.representation.schema": "spo_legal/representation/schema.py",
}
PACKET_CHECK_FILES = {
    # Archives up to builder 0.9.3 hold the pre-refactor module; 0.9.4 holds the new one.
    "spo_legal.packets": "spo_legal/packets.py",
    "spo_legal.checks.inputs.packet": "spo_legal/checks/inputs/packet.py",
}
_CACHE: dict[Path, tuple[str, ModuleType, ModuleType]] = {}


def archive_modules(names: list[str]) -> dict[str, str]:
    """Locate exact archived dependencies across the recorded folder layouts."""
    modules = {}
    if "data_preparation/paths.py" in names:
        modules["data_preparation.paths"] = "data_preparation/paths.py"
    schema = {name: path for name, path in SCHEMA_FILES.items() if path in names}
    if len(schema) != 1:
        raise ValueError("Code archive has missing or ambiguous SR schema dependencies.")
    if (
        "spo_legal.representation.schema" in schema
        and "spo_legal/representation/__init__.py" not in names
    ):
        raise ValueError("Code archive is missing the representation package.")
    modules.update(schema)
    packet_check = {name: path for name, path in PACKET_CHECK_FILES.items() if path in names}
    if len(packet_check) != 1:
        raise ValueError("Code archive has missing or ambiguous packet-check dependencies.")
    modules.update(packet_check)
    reader = (
        {"data_preparation.xml_source": "data_preparation/xml_source.py"}
        if "data_preparation/xml_source.py" in names
        else {"reasoning_candidates": "data/indo-law-cleaned/scripts/reasoning_candidates.py"}
    )
    modules.update(reader)
    for name in ("build_packet", "batch"):
        candidates = {f"{folder}/{name}.py" for folder in (SCRIPT_ROOT, LEGACY_SCRIPT_ROOT)}
        present = candidates.intersection(names)
        if len(present) != 1:
            raise ValueError(f"Code archive has missing or ambiguous {name} module.")
        modules[name] = present.pop()
    return modules


def batch_directory(path: Path) -> Path:
    output = resolve_project_path(path, PROJECT_ROOT)
    root = (EXPERIMENT_ROOT / "outputs").resolve()
    if (
        not root.is_relative_to(EXPERIMENT_ROOT.resolve())
        or output == root or not output.is_relative_to(root)
    ):
        raise ValueError("Batch directory must be inside this experiment's outputs/.")
    return output


def load_batch(path: Path) -> tuple[ModuleType, ModuleType]:
    """Execute archived modules in a private namespace, preserving the real data paths."""
    output = batch_directory(path)
    metadata = json.loads((output / "batch.json").read_text(encoding="utf-8-sig"))
    if not isinstance(metadata, dict):
        raise ValueError("Invalid batch metadata.")
    archive_path = output / "01_inputs/code.zip"
    archive_raw = archive_path.read_bytes()
    fingerprint = hashlib.sha256(archive_raw).hexdigest()
    if metadata.get("code_sha256") != fingerprint:
        raise ValueError("The batch code archive differs from its recorded fingerprint.")
    cached = _CACHE.get(output)
    if cached is not None and cached[0] == fingerprint:
        return cached[1], cached[2]

    with ZipFile(io.BytesIO(archive_raw)) as archive:
        names = archive.namelist()
        module_files = archive_modules(names)
        if len(names) != len(set(names)) or not set(module_files.values()).issubset(names):
            raise ValueError("Code archive has duplicate entries or missing builder dependencies.")
        sources = {name: archive.read(name) for name in names}

    identity = hashlib.sha256(str(output).encode("utf-8")).hexdigest()[:12]
    prefix = f"_sectionizer_{identity}_{fingerprint[:12]}"
    packages = [prefix, f"{prefix}.spo_legal", f"{prefix}.data_preparation"]
    if "spo_legal.representation.schema" in module_files:
        packages.append(f"{prefix}.spo_legal.representation")
    if "spo_legal.checks.inputs.packet" in module_files:
        packages += [f"{prefix}.spo_legal.checks", f"{prefix}.spo_legal.checks.inputs"]
    for name in packages:
        package = ModuleType(name)
        package.__package__ = name
        package.__path__ = []
        sys.modules[name] = package
        parent, _, child = name.rpartition(".")
        if parent:
            setattr(sys.modules[parent], child, package)
    modules: dict[str, ModuleType] = {}

    def archived_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level == 0:
            if name in modules:
                return modules[name]
            if name in ("spo_legal", "data_preparation") or name.startswith(
                ("spo_legal.", "data_preparation.")
            ):
                raise ImportError(f"Dependency is not loaded from this batch's archive: {name}")
        # Relative imports resolve inside the private package, never the live project.
        return builtins.__import__(name, globals, locals, fromlist, level)

    def load_module(name: str, relative: str) -> ModuleType:
        qualified = f"{prefix}.{name}"
        module = ModuleType(qualified)
        module.__file__ = str(PROJECT_ROOT / relative)
        module.__package__ = qualified.rpartition(".")[0]
        module.__dict__["__builtins__"] = {
            **vars(builtins), "__import__": archived_import,
        }
        modules[name] = module
        sys.modules[qualified] = module
        parent, _, child = qualified.rpartition(".")
        setattr(sys.modules[parent], child, module)
        exec(compile(sources[relative], f"{archive_path}!{relative}", "exec"), module.__dict__)
        return module

    # Newer schema snapshots import this class; older snapshots define it themselves.
    if "spo_legal/errors.py" in sources:
        load_module("spo_legal.errors", "spo_legal/errors.py")
    for name, relative in module_files.items():
        load_module(name, relative)
    builder, coordinator = modules["build_packet"], modules["batch"]
    if builder.VERSION != metadata.get("builder_version"):
        raise ValueError("Archived builder version differs from batch metadata.")

    # Relocate filesystem access while preserving the archived selection/build rules.
    builder.PROJECT_ROOT = PROJECT_ROOT
    builder.EXPERIMENT_ROOT = EXPERIMENT_ROOT
    builder.PHASE_ROOT = EXPERIMENT_ROOT.parent
    builder.SCHEMA_PATH = EXPERIMENT_ROOT / "config/selection.schema.json"
    builder.batch_directory = batch_directory

    def verify_archive(batch_path: Path, batch_metadata: dict) -> None:
        """Authenticate the archive whose bytes were executed, rather than live files."""
        if batch_directory(batch_path) != output:
            raise ValueError("Frozen runtime belongs to a different batch.")
        if (
            batch_metadata.get("code_sha256") != fingerprint
            or archive_path.read_bytes() != archive_raw
        ):
            raise ValueError("The batch code archive changed after its runtime was loaded.")

    # All builder dependencies above came from this exact, fingerprint-checked archive.
    builder.verify_code_snapshot = verify_archive
    _CACHE[output] = (fingerprint, builder, coordinator)
    return builder, coordinator


def build_main() -> int:
    parser = argparse.ArgumentParser(description="Build a packet using its batch's frozen code.")
    parser.add_argument("--batch-dir", type=Path, required=True)
    parser.add_argument("--case-id", required=True)
    parser.add_argument(
        "--selection-method", choices=("agent_proposal", "manual"), default="agent_proposal",
    )
    args = parser.parse_args()
    try:
        builder, _ = load_batch(args.batch_dir)
    except (OSError, UnicodeError, ValueError, ImportError, BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    return builder.main()
