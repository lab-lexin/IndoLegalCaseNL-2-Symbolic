"""Retrieve the specified latest version using shorter local artifact paths."""

from __future__ import annotations

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from urllib.request import urlopen

from kagglesdk.kernels.types.kernels_api_service import (
    ApiGetKernelRequest,
    ApiListKernelSessionOutputRequest,
)

from kaggle.api.kaggle_api_extended import KaggleApi

EXPERIMENT_DIR = Path(__file__).resolve().parent
REMOTE_ROOT = PurePosixPath("spo_legal/small_lm/kaggle/work")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, required=True)
    args = parser.parse_args()
    if args.version < 1:
        parser.error("--version must be positive")
    metadata = json.loads((EXPERIMENT_DIR / "kernel-metadata.json").read_text())
    owner, slug = metadata["id"].split("/")
    api = KaggleApi()
    api.authenticate()
    files = []
    log = ""
    with api.build_kaggle_client() as client:
        version_request = ApiGetKernelRequest()
        version_request.user_name = owner
        version_request.kernel_slug = slug
        current = client.kernels.kernels_api_client.get_kernel(version_request)
        if current.metadata.current_version_number != args.version:
            raise RuntimeError("requested_version_is_not_latest")
        request = ApiListKernelSessionOutputRequest()
        request.user_name = owner
        request.kernel_slug = slug
        request.page_size = 100
        while True:
            response = client.kernels.kernels_api_client.list_kernel_session_output(
                request
            )
            files.extend(response.files or [])
            log = log or response.log
            if not response.next_page_token:
                break
            request.page_token = response.next_page_token
    run_prefixes = {
        PurePosixPath(*path.parts[: len(REMOTE_ROOT.parts) + 2])
        for item in files
        if (path := PurePosixPath(item.file_name)).is_relative_to(REMOTE_ROOT / "runs")
    }
    if len(run_prefixes) != 1:
        raise RuntimeError("expected_exactly_one_remote_run")
    run_prefix = run_prefixes.pop()
    destination = EXPERIMENT_DIR / "work/downloads" / ("version-" + str(args.version))
    destination.mkdir(parents=True, exist_ok=True)
    planned = []
    for item in files:
        remote = PurePosixPath(item.file_name)
        prefix = run_prefix if remote.is_relative_to(run_prefix) else REMOTE_ROOT
        local = remote.relative_to(prefix) if remote.is_relative_to(prefix) else remote
        if local.is_absolute() or any(part in ("..", "") for part in local.parts):
            raise RuntimeError("unsafe_remote_output_path")
        target = destination.joinpath(*local.parts).resolve()
        if not target.is_relative_to(destination.resolve()):
            raise RuntimeError("unsafe_local_output_path")
        planned.append((item, target))
    if len({target for _, target in planned}) != len(planned):
        raise RuntimeError("duplicate_local_output_path")

    def retrieve(entry: tuple) -> dict:
        item, target = entry
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(target.suffix + ".partial")
        checksum = hashlib.sha256()
        with urlopen(item.url, timeout=120) as remote, partial.open("wb") as output:
            while block := remote.read(1024 * 1024):
                checksum.update(block)
                output.write(block)
        partial.replace(target)
        return {
            "remote_path": item.file_name,
            "local_path": target.relative_to(destination).as_posix(),
            "sha256": checksum.hexdigest(),
            "size_bytes": target.stat().st_size,
        }

    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts = list(pool.map(retrieve, planned))
    with api.build_kaggle_client() as client:
        current = client.kernels.kernels_api_client.get_kernel(version_request)
        if current.metadata.current_version_number != args.version:
            raise RuntimeError("latest_version_changed_during_retrieval")
    (destination / "kernel.log").write_text(log, encoding="utf-8")
    receipt = {
        "kernel": metadata["id"],
        "version": args.version,
        "remote_run_prefix": str(run_prefix),
        "files": receipts,
    }
    (destination / "retrieval.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"downloaded_files": len(receipts), "output": str(destination)}))


if __name__ == "__main__":
    main()
