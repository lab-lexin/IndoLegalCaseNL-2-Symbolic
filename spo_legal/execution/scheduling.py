"""Bound concurrent cases while keeping all batch recording on the coordinator."""

from __future__ import annotations

import signal
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from threading import Event, current_thread, main_thread

from spo_legal.errors import InputError

# Both shared chat transports isolate streams and lock lazy client configuration.
CONCURRENT_PROVIDERS = frozenset({"chat_endpoint", "openrouter"})


def validate_concurrency(value: int) -> None:
    if type(value) is not int or not 1 <= value <= 64:
        raise InputError("invalid_case_concurrency")


def run_concurrent_cases(
    entries, *, concurrency, worker, on_start, on_result, on_error, on_interrupt
) -> bool:
    """Stop dispatch on failure/SIGINT, drain active work, and return interruption state.

    Only the worker runs on a thread. Callbacks and aggregate writes run on the
    calling thread. SIGINT requests a drain because Python cannot safely terminate
    another thread or infer whether its HTTP generation has stopped.
    """
    interrupted = Event()
    previous_handler = None
    owns_signal = current_thread() is main_thread()
    if owns_signal:
        previous_handler = signal.signal(signal.SIGINT, lambda *_: interrupted.set())
    pool = ThreadPoolExecutor(max_workers=concurrency, thread_name_prefix="spo-case")
    pending = {}
    remaining = iter(entries)
    stopped = False
    interrupt_reported = False
    try:
        while True:
            if interrupted.is_set() and not interrupt_reported:
                stopped = True
                interrupt_reported = True
                on_interrupt()
            while (
                not stopped and not interrupted.is_set() and len(pending) < concurrency
            ):
                entry = next(remaining, None)
                if entry is None:
                    break
                future = pool.submit(worker, entry)
                pending[future] = entry
                on_start(entry)
            if not pending:
                break
            done, _ = wait(pending, timeout=0.2, return_when=FIRST_COMPLETED)
            # Process all observed completions before dispatching replacements.
            for future in done:
                entry = pending.pop(future)
                try:
                    result = future.result()
                except BaseException as error:
                    stopped = True
                    if isinstance(error, KeyboardInterrupt):
                        interrupted.set()
                    on_error(entry, error)
                else:
                    stopped = on_result(entry, result) or stopped
        return interrupted.is_set()
    finally:
        pool.shutdown(wait=True)
        if owns_signal:
            signal.signal(signal.SIGINT, previous_handler)
