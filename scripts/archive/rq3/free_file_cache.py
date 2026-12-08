"""Keep our own model files from filling the DGX page cache while an SFT chain runs.

The GB10 shares one memory pool between CPU and GPU. Hash checks and loads of the merged
exports leave them in the page cache, which counts as available but not as free, and
vLLM's first CUDA call then failed with out-of-memory (3 December). This asks the kernel
to drop clean cached pages of our own weight files (posix_fadvise). It needs no root,
deletes nothing, changes no file and does not touch other users' files. It ends when no
run_sft_final.sh is running.
"""
import glob
import os
import time
from datetime import datetime

MIN_FREE_GIB = 45
PATTERNS = (
    "work/training/exports/*/*.safetensors",
    "work/serving/cache/weights/**/blobs/*",
    # Saved checkpoints also stay cached (0.54 GB each, all kept).
    "runs/training/*/checkpoints/*/*",
)


def free_gib():
    with open("/proc/meminfo") as handle:
        for line in handle:
            if line.startswith("MemFree:"):
                return int(line.split()[1]) / 1048576


def chain_running():
    for name in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            argv = open(name, "rb").read().split(b"\0")
        except OSError:
            continue
        if len(argv) > 1 and os.path.basename(argv[0]) == b"bash" and argv[1].endswith(b"run_sft_final.sh"):
            return True
    return False


last = 0.0
while chain_running():
    before = free_gib()
    if before < MIN_FREE_GIB:
        for pattern in PATTERNS:
            for name in glob.glob(pattern, recursive=True):
                try:
                    handle = os.open(name, os.O_RDONLY)
                except OSError:
                    continue
                try:
                    os.posix_fadvise(handle, 0, 0, os.POSIX_FADV_DONTNEED)
                finally:
                    os.close(handle)
        after = free_gib()
        if after - before > 2 and time.time() - last > 5:
            print(f"{datetime.now():%F %T} free {before:.0f} -> {after:.0f} GiB", flush=True)
            last = time.time()
    time.sleep(3)
print(f"{datetime.now():%F %T} no chain running, stopping", flush=True)
