"""Pinned llama.cpp build, public GGUF download, and loopback inference server."""

from __future__ import annotations

import csv
import ctypes
import hashlib
import json
import os
import shutil
import socket
import subprocess
import tarfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def write_json(path: Path, value: object) -> None:
    """Replace one metadata snapshot atomically, retaining real Unicode text."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(json_bytes(value))
    temporary.replace(path)


def digest(path: Path) -> str:
    checksum = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def json_bytes(value: object) -> bytes:
    """Use the same encoding for saved request artifacts and HTTP requests."""
    return (
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ).encode("utf-8")


def gpu_snapshot() -> list[dict]:
    """Report device-wide memory, not PyTorch tensor allocations."""
    result = subprocess.run(
        [
            "nvidia-smi",
            "--query-gpu=index,name,memory.total,memory.used,driver_version",
            "--format=csv,noheader,nounits",
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    return [
        {
            "index": int(row[0]),
            "name": row[1].strip(),
            "total_mib": float(row[2]),
            "used_mib": float(row[3]),
            "driver_version": row[4].strip(),
        }
        for row in csv.reader(result.stdout.splitlines(), skipinitialspace=True)
        if row
    ]


def download(url: str, target: Path, expected_sha256: str | None = None) -> None:
    """Reuse only complete verified weights; interrupted downloads stay separate."""
    if target.is_file() and (
        expected_sha256 is None or digest(target) == expected_sha256
    ):
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".partial")
    with urlopen(url, timeout=120) as response, partial.open("wb") as output:
        shutil.copyfileobj(response, output, length=1024 * 1024)
    if expected_sha256 is not None and digest(partial) != expected_sha256:
        raise RuntimeError("download_hash_mismatch")
    partial.replace(target)


def cuda_driver_library() -> Path:
    """Locate the real loaded driver when a container lacks a libcuda.so link."""
    _driver = ctypes.CDLL("libcuda.so.1")
    for line in Path("/proc/self/maps").read_text(encoding="utf-8").splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) == 6:
            candidate = Path(fields[5])
            if candidate.name.startswith("libcuda.so") and candidate.is_file():
                return candidate.resolve(strict=True)
    raise RuntimeError("cuda_driver_library_path_missing")


def prepare_engine(settings: dict, cache: Path, evidence: Path) -> Path:
    """Compile the selected source revision for T4; never change the host driver."""
    specification = settings["engine"]
    commit = specification["commit"]
    source = cache / "engine" / commit
    binary = source / "build" / "bin" / "llama-server"
    archive = cache / "engine" / (commit + ".tar.gz")
    download("https://codeload.github.com/ggml-org/llama.cpp/tar.gz/" + commit, archive)
    snapshot_marker = source / ".snapshot-complete"
    if not snapshot_marker.is_file():
        with tarfile.open(archive) as package:
            for member in package.getmembers():
                parts = Path(member.name).parts
                if not parts or len(parts) == 1:
                    continue
                relative = Path(*parts[1:])
                target = (source / relative).resolve()
                if not target.is_relative_to(source.resolve()):
                    raise RuntimeError("unsafe_engine_archive")
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with (
                        package.extractfile(member) as input_file,
                        target.open("wb") as output,
                    ):
                        shutil.copyfileobj(input_file, output)
                else:
                    raise RuntimeError("unsupported_engine_archive_member")
        snapshot_marker.write_text(commit + "\n", encoding="ascii")
    driver_library = cuda_driver_library()
    commands = [
        [
            "cmake",
            "-S",
            str(source),
            "-B",
            str(source / "build"),
            "-DCMAKE_BUILD_TYPE=Release",
            "-DGGML_CUDA=ON",
            "-DCUDA_cuda_driver_LIBRARY:FILEPATH=" + str(driver_library),
            "-DGGML_NATIVE=OFF",
            "-DCMAKE_CUDA_ARCHITECTURES=" + specification["cuda_architectures"],
            "-DLLAMA_BUILD_TESTS=OFF",
            "-DLLAMA_BUILD_EXAMPLES=OFF",
            "-DLLAMA_BUILD_SERVER=ON",
            "-DLLAMA_BUILD_APP=OFF",
            "-DLLAMA_BUILD_UI=OFF",
            "-DLLAMA_USE_PREBUILT_UI=OFF",
        ],
        [
            "cmake",
            "--build",
            str(source / "build"),
            "--target",
            "llama-server",
            "--parallel",
            str(specification["build_jobs"]),
        ],
    ]
    write_json(
        evidence / "build.json",
        {
            "source_commit": commit,
            "archive_sha256": digest(archive),
            "cuda_driver_library": str(driver_library),
            "commands": commands,
        },
    )
    # CMake rechecks its inputs and keeps a compatible existing build incrementally.
    with (evidence / "build.log").open("w", encoding="utf-8") as log:
        for command in commands:
            subprocess.run(command, stdout=log, stderr=log, check=True)
    if not binary.is_file():
        raise RuntimeError("engine_binary_missing")
    write_json(
        evidence / "binary.json", {"sha256": digest(binary), "source_commit": commit}
    )
    return binary


def prepare_model(settings: dict, cache: Path) -> Path:
    specification = settings["model"]
    target = cache / "models" / specification["revision"] / specification["filename"]
    url = "https://huggingface.co/{}/resolve/{}/{}".format(
        specification["repository"],
        specification["revision"],
        specification["filename"],
    )
    download(url, target, specification["sha256"])
    if target.stat().st_size != specification["size_bytes"]:
        raise RuntimeError("model_size_mismatch")
    return target


class Server:
    """One model in one local process; completion requests are never retried."""

    def __init__(self, binary: Path, model: Path, settings: dict, evidence: Path):
        self.settings = settings
        self.evidence = evidence
        self.process = None
        self.log = None
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            self.port = reservation.getsockname()[1]
        self.base_url = "http://127.0.0.1:" + str(self.port)
        engine = settings["engine"]
        self.command = [
            str(binary),
            "--model",
            str(model),
            "--host",
            "127.0.0.1",
            "--port",
            str(self.port),
            "--ctx-size",
            str(engine["context_size"]),
            "--parallel",
            "1",
            "--n-gpu-layers",
            str(engine["gpu_layers"]),
            "--split-mode",
            "none",
            "--main-gpu",
            "0",
            "--batch-size",
            str(engine["batch_size"]),
            "--ubatch-size",
            str(engine["micro_batch_size"]),
            "--flash-attn",
            engine["flash_attention"],
            "--cache-type-k",
            engine["cache_type_k"],
            "--cache-type-v",
            engine["cache_type_v"],
            "--jinja",
            "--chat-template-kwargs",
            '{"enable_thinking":false}',
            "--reasoning",
            "off",
            "--no-context-shift",
            "--fit",
            "off",
            "--no-cache-prompt",
            "--no-mmproj",
            "--perf",
            "--timeout",
            str(engine["request_timeout_seconds"]),
        ]

    def request(
        self, route: str, body: dict | None = None, response_path: Path | None = None
    ) -> dict:
        payload = None if body is None else json_bytes(body)
        request = Request(
            self.base_url + route,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(
                request, timeout=self.settings["engine"]["request_timeout_seconds"]
            ) as response:
                raw = response.read()
        except HTTPError as error:
            if response_path is not None:
                response_path.write_bytes(error.read())
            raise
        if response_path is not None:
            response_path.write_bytes(raw)
        value = json.loads(raw)
        if not isinstance(value, dict):
            raise RuntimeError("unexpected_engine_response")
        return value

    def __enter__(self):
        environment = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("LLAMA_ARG_")
        }
        environment["CUDA_VISIBLE_DEVICES"] = self.settings["engine"]["visible_devices"]
        write_json(
            self.evidence / "server_command.json",
            {
                "command": self.command,
                "CUDA_VISIBLE_DEVICES": environment["CUDA_VISIBLE_DEVICES"],
            },
        )
        self.log = (self.evidence / "server.log").open("w", encoding="utf-8")
        self.process = subprocess.Popen(
            self.command, stdout=self.log, stderr=self.log, env=environment
        )
        deadline = time.monotonic() + self.settings["engine"]["startup_timeout_seconds"]
        try:
            while time.monotonic() < deadline:
                if self.process.poll() is not None:
                    raise RuntimeError("engine_exited_during_startup")
                try:
                    if self.request("/health").get("status") == "ok":
                        write_json(self.evidence / "props.json", self.request("/props"))
                        return self
                except (HTTPError, URLError, TimeoutError):
                    pass
                time.sleep(1)
            raise RuntimeError("engine_startup_timeout")
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *_):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.log is not None:
            self.log.close()
