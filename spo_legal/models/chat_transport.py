"""Shared chat/SSE transport with bounded retries and durable attempt evidence."""

from __future__ import annotations

import contextlib
import hashlib
import json
import math
import os
import socket
import time
from collections.abc import Callable
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from spo_legal.storage import ArtifactIOError, atomic_json, atomic_write
from spo_legal.models.contracts import Completion, CompletionFailure, PreparedRequest
from spo_legal.models.streaming import choice_deltas, decode_event
from spo_legal.checks.generation.stream import StreamGuard, StreamGuardError, stream_guard_policy
from spo_legal.models.retry import TRANSIENT_HTTP, retry_after_seconds, retry_policy
from spo_legal.models.transport import classify_transport


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def write_status(path: Path, value: dict) -> None:
    atomic_json(path, value)


def save_progress(path: Path, value: dict, warnings: list[dict]) -> None:
    """A failed status snapshot must not cancel or replay a generation."""
    try:
        write_status(path, value)
    except ArtifactIOError as error:
        if error.details not in warnings:
            warnings.append(error.details)


def normalized_usage(usage: dict | None) -> dict:
    usage = usage or {}
    details = usage.get("completion_tokens_details") or {}
    prompt = usage.get("prompt_tokens_details") or {}
    fields = {
        "input_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("completion_tokens"),
        "thinking_tokens": details.get("reasoning_tokens")
        if isinstance(details, dict)
        else None,
        "cached_input_tokens": prompt.get("cached_tokens")
        if isinstance(prompt, dict)
        else None,
        "total_tokens": usage.get("total_tokens"),
    }
    return {
        name: item if type(item) is int and item >= 0 else None
        for name, item in fields.items()
    }


class ChatClient:
    provider = "chat_endpoint"
    use_environment_proxy = False

    def __init__(self, connection: dict, token: str | None, timeout: float):
        self.connection, self.token, self.timeout = connection, token, timeout
        self.guard_policy = stream_guard_policy(connection.get("stream_guard"))

    def model_matches(self, requested: str, returned: str | None) -> bool:
        # Declared aliases name the same snapshot as reported by a hosted gateway.
        accepted = self.connection.get("model_aliases", {}).get(requested, [])
        return returned == requested or returned in accepted

    def safe_error(self, value: dict) -> dict:
        """Retain bounded provider diagnostics, redacting any echoed bearer token."""
        source = value.get("error", value)
        if not isinstance(source, dict):
            return {}
        result = {}
        for key in ("code", "message", "status"):
            item = source.get(key)
            if isinstance(item, str):
                item = item.replace(self.token, "[REDACTED]") if self.token else item
                result[key] = item[:2000]
            elif type(item) is int:
                result[key] = item
        return result

    def open(self, suffix: str, body: bytes, timeout: float):
        headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
        if self.token is not None:
            headers["Authorization"] = "Bearer " + self.token
        base = self.connection["base_url"]
        if suffix == "/tokenize":
            base = base.removesuffix("/v1")
        request = Request(base + suffix, data=body, headers=headers)
        # urllib handlers retain request state. Keep them local to each HTTP call
        # so a shared runtime never shares handlers between concurrent streams.
        handlers = [NoRedirect()]
        if not self.use_environment_proxy:
            handlers.insert(0, ProxyHandler({}))
        opener = build_opener(*handlers)
        return opener.open(request, timeout=timeout)

    def complete(
        self, request: PreparedRequest, artifact_dir: Path | None
    ) -> Completion:
        """Retry transport failures only; never join partial responses or alter input."""
        started = time.monotonic()
        policy = self.connection.get("retry") or retry_policy(None, default_attempts=1)
        transport = None
        if artifact_dir is not None:
            transport = artifact_dir / "transport"
            (transport / "attempts").mkdir(parents=True, exist_ok=False)
        attempts = []
        recording_warnings = []

        def aggregate(metadata: dict) -> dict:
            submitted_attempts = [item for item in attempts if item.get("model_called")]
            counters = {}
            for name in normalized_usage(None):
                known = [item["normalized_usage"].get(name) for item in attempts]
                available = [value for value in known if value is not None]
                counters[name] = sum(available) if available else None
            return {
                **metadata,
                "model_called": any(item.get("model_called", False) for item in attempts),
                "attempts": list(attempts),
                "recording_warnings": [
                    *recording_warnings,
                    *(warning for item in attempts for warning in item.get("recording_warnings", [])),
                ],
                "normalized_usage": counters,
                "usage_aggregation": "all_reported_attempts",
                "usage_complete": all(
                    all(item["normalized_usage"].get(name) is not None
                        for name in ("input_tokens", "output_tokens", "total_tokens"))
                    for item in submitted_attempts
                ),
                "unreported_attempts": sum(
                    not any(value is not None for value in item["normalized_usage"].values())
                    for item in submitted_attempts
                ),
                "native_usage_scope": "last_attempt",
                "reported_cost": sum(
                    cost for item in attempts
                    for cost in [(item.get("native_usage") or {}).get("cost")]
                    if type(cost) in (int, float) and math.isfinite(cost) and cost >= 0
                ),
                "cost_complete": all(
                    type((item.get("native_usage") or {}).get("cost")) in (int, float)
                    and math.isfinite(item["native_usage"]["cost"])
                    and item["native_usage"]["cost"] >= 0
                    for item in submitted_attempts
                ),
                "wall_seconds": round(time.monotonic() - started, 3),
                "retry_policy": policy,
                "prior_uncertain_attempts": [
                    item["attempt"] for item in attempts[:-1]
                    if item["request_state"] == "uncertain"
                ],
                "transport_artifacts": "transport/" if transport is not None else None,
            }

        for number in range(1, policy["max_attempts"] + 1):
            attempt_dir = transport / "attempts" / f"{number:02d}" if transport else None
            if attempt_dir is not None:
                attempt_dir.mkdir(exist_ok=False)

            def progress(state: dict) -> None:
                if transport is not None:
                    save_progress(transport / "progress.json", {
                        **state, "previous_attempts": list(attempts),
                        "retry_policy": policy,
                    }, recording_warnings)
            try:
                result = self._complete_once(request, attempt_dir, number, progress)
            except CompletionFailure as error:
                item = {
                    **error.metadata, "attempt": number, "status": "failed",
                    "category": error.category,
                }
                attempts.append(item)
                delay = policy["backoff_seconds"][min(number - 1, 1)]
                requested_wait = item.get("retry_after_seconds")
                retry = item.get("retryable", False) and number < policy["max_attempts"]
                if requested_wait is not None:
                    # Do not retry sooner than requested, or block indefinitely.
                    retry = retry and requested_wait <= policy["max_retry_after_seconds"]
                    delay = max(delay, requested_wait)
                item["will_retry"] = retry
                item["retry_delay_seconds"] = delay if retry else None
                metadata = aggregate(error.metadata)
                if transport is not None:
                    save_progress(transport / "progress.json", {
                        **metadata, "status": "retry_wait" if retry else "failed",
                        "category": error.category, "automatic_retry": retry,
                    }, recording_warnings)
                if not retry:
                    raise CompletionFailure(
                        error.category, list(attempts), text=error.text, metadata=metadata,
                    ) from None
                try:
                    time.sleep(delay)
                except KeyboardInterrupt:
                    if transport is not None:
                        save_progress(transport / "progress.json", {
                            **metadata, "status": "interrupted", "automatic_retry": False,
                        }, recording_warnings)
                    raise
                continue
            attempts.append({
                **result.metadata, "attempt": number, "status": "completed",
                "retryable": False,
            })
            metadata = aggregate(result.metadata)
            if transport is not None:
                save_progress(transport / "progress.json", {
                    **metadata, "status": "completed", "automatic_retry": number > 1,
                }, recording_warnings)
            metadata["recording_warnings"] = [
                *recording_warnings,
                *(warning for item in attempts for warning in item.get("recording_warnings", [])),
            ]
            return Completion(result.text, metadata, result.reasoning)

    def _complete_once(
        self, request: PreparedRequest, transport: Path | None, attempt: int,
        progress: Callable[[dict], None],
    ) -> Completion:
        """Perform one request and retain its own partial content and counters."""
        started = time.monotonic()
        text, reasoning = [], []
        usage, finish, returned_model, first_output = None, None, None, None
        done, events, prompt_check = False, 0, {"status": "not_supported_by_connection"}
        submitted = False
        rejected = False
        provider_failed = False
        retryable = False
        retry_after = None
        network_io = False
        timeout_scope = None
        transport_error = None
        guard_failure = None
        manual_stop = None
        next_stop_check = 0.0
        content_guard = StreamGuard(
            self.guard_policy, "content", json_mode="response_format" in request.body,
        )
        reasoning_guard = StreamGuard(self.guard_policy, "reasoning")
        recording_warnings = []
        upstream_provider = response_id = router_metadata = provider_error = None
        state = {"status": "preparing", "attempt": attempt, "automatic_retry": attempt > 1}
        remaining_context = request.generation_config.get("max_tokens") == "remaining_context"
        max_tokens = request.body.get("max_tokens")
        encoded_body = request.encoded_body
        effective_request_sha256 = hashlib.sha256(encoded_body).hexdigest()
        effective_request_file = None

        def check_manual_stop(*, force: bool = False) -> None:
            nonlocal next_stop_check
            now = time.monotonic()
            if transport is None or finish is not None or (now < next_stop_check and not force):
                return
            next_stop_check = now + 0.5
            try:
                stop = json.loads((transport / "stop_request.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return
            if (
                isinstance(stop, dict)
                and stop.get("effective_request_sha256") == effective_request_sha256
                and isinstance(stop.get("reason"), str)
                and stop["reason"].strip()
            ):
                raise StreamGuardError("manual_generation_stop", stop)

        def metadata():
            return {
                "provider": self.provider,
                "model_called": submitted,
                "request_state": (
                    "completed"
                    if done and finish is not None
                    else "rejected"
                    if rejected
                    else "provider_failed"
                    if provider_failed
                    else "client_aborted"
                    if guard_failure is not None or manual_stop is not None
                    else "uncertain"
                    if submitted
                    else "not_submitted"
                ),
                "requested_model": request.body["model"],
                "returned_model": returned_model,
                "upstream_provider": upstream_provider,
                "response_id": response_id,
                "router_metadata": router_metadata,
                "provider_error": provider_error,
                "retryable": retryable,
                "retry_after_seconds": retry_after,
                "transport_error": transport_error,
                "stream_guard": dict(self.guard_policy),
                "stream_guard_failure": guard_failure,
                "manual_stop_supported": transport is not None,
                "manual_stop": manual_stop,
                "recording_warnings": recording_warnings,
                "finish_reason": finish,
                "output_budget": {
                    "max_tokens": max_tokens,
                    "policy": "remaining_context" if remaining_context else "fixed",
                    "reasoning": request.body.get("reasoning"),
                    "exhausted": finish == "length",
                },
                "effective_request_sha256": effective_request_sha256,
                "effective_request_file": effective_request_file,
                "wall_seconds": round(time.monotonic() - started, 3),
                "first_output_seconds": first_output,
                "stream_events": events,
                "normalized_usage": normalized_usage(usage),
                "native_usage": usage,
                "prompt_preflight": prompt_check,
                "connection_sha256": self.connection["configuration_sha256"],
                "model_identity": self.connection.get("model_identity", {}),
                "model_identity_source": "declared_connection_not_remotely_attested",
                "transport_artifacts": "transport/" if transport is not None else None,
            }

        def save(status: str, category: str | None = None):
            state.update(
                status=status,
                category=category,
                **metadata(),
                content_characters=sum(map(len, text)),
                reasoning_characters=sum(map(len, reasoning)),
            )
            if transport is not None:
                save_progress(transport / "progress.json", state, recording_warnings)
            progress(state)

        try:
            with contextlib.ExitStack() as stack:
                raw = visible = thoughts = None
                if transport is not None:
                    raw = stack.enter_context((transport / "response.sse").open("xb"))
                    visible = stack.enter_context(
                        (transport / "response.partial.txt").open("x", encoding="utf-8")
                    )
                    thoughts = stack.enter_context(
                        (transport / "reasoning.partial.txt").open(
                            "x", encoding="utf-8"
                        )
                    )
                save("preparing")
                if remaining_context and not self.connection["capabilities"]["tokenize"]:
                    raise ValueError("remaining_context_budget_requires_endpoint_tokenization")
                if self.connection["capabilities"]["tokenize"]:
                    body = {
                        "model": request.body["model"],
                        "messages": request.body["messages"],
                        "add_generation_prompt": True,
                    }
                    if "chat_template_kwargs" in request.body:
                        body["chat_template_kwargs"] = request.body[
                            "chat_template_kwargs"
                        ]
                    network_io = True
                    with self.open(
                        "/tokenize", json.dumps(body).encode(), min(self.timeout, 60)
                    ) as response:
                        tokenization_body = response.read(4 * 1024 * 1024)
                        network_io = False
                        tokenization = json.loads(tokenization_body)
                    count = (
                        tokenization.get("count")
                        if isinstance(tokenization, dict)
                        else None
                    )
                    if type(count) is not int or count < 1:
                        raise ValueError("invalid_tokenization")
                    prompt_check = {
                        "status": "checked",
                        "prompt_tokens": count,
                        "context_capacity": self.connection["context_capacity"],
                    }
                    if remaining_context:
                        max_tokens = self.connection["context_capacity"] - count
                        if max_tokens <= 0:
                            raise ValueError("prompt_exceeds_context_no_truncation")
                        body = {**request.body, "max_tokens": max_tokens}
                        encoded_body = json.dumps(
                            body, ensure_ascii=False, allow_nan=False, separators=(",", ":")
                        ).encode("utf-8")
                        effective_request_sha256 = hashlib.sha256(encoded_body).hexdigest()
                        if transport is not None:
                            atomic_write(transport / "request.json", encoded_body)
                            effective_request_file = f"transport/attempts/{attempt:02d}/request.json"
                    if (
                        count + max_tokens
                        > self.connection["context_capacity"]
                    ):
                        raise ValueError(
                            "prompt_and_output_budget_exceed_context_no_truncation"
                        )
                remaining = self.timeout - (time.monotonic() - started)
                if remaining <= 0:
                    timeout_scope = "request_deadline"
                    raise TimeoutError
                idle = min(self.connection["idle_timeout_seconds"], remaining)
                last_saved = time.monotonic()
                save("generating")
                submitted = True
                network_io = True
                with self.open(
                    "/chat/completions", encoded_body, idle
                ) as response:
                    network_io = False
                    if "text/event-stream" not in response.headers.get(
                        "Content-Type", ""
                    ):
                        raise ValueError("expected_event_stream")
                    while True:
                        check_manual_stop()
                        if time.monotonic() - started > self.timeout:
                            timeout_scope = "request_deadline"
                            raise TimeoutError
                        network_io = True
                        try:
                            line = response.readline(4 * 1024 * 1024 + 1)
                        except TimeoutError:
                            check_manual_stop(force=True)
                            timeout_scope = "stream_read"
                            raise
                        network_io = False
                        if not line:
                            break
                        if raw is not None:
                            raw.write(line)
                            raw.flush()
                        if len(line) > 4 * 1024 * 1024:
                            raise ValueError("oversized_stream_event")
                        completed, chunk = decode_event(line)
                        if completed:
                            done = True
                            break
                        if chunk is None:
                            continue
                        if "error" in chunk:
                            provider_error = self.safe_error(chunk)
                            raise ValueError("endpoint_stream_error")
                        events += 1
                        returned_model = chunk.get("model", returned_model)
                        if isinstance(chunk.get("provider"), str):
                            upstream_provider = chunk["provider"]
                        if isinstance(chunk.get("id"), str):
                            response_id = chunk["id"]
                        if isinstance(chunk.get("openrouter_metadata"), dict):
                            router_metadata = chunk["openrouter_metadata"]
                        if chunk.get("usage") is not None:
                            if not isinstance(chunk["usage"], dict):
                                raise ValueError("invalid_stream_usage")
                            usage = chunk["usage"]
                        for delta in choice_deltas(chunk):
                            content, thought = delta.content, delta.reasoning
                            if content or thought:
                                if first_output is None:
                                    first_output = round(time.monotonic() - started, 3)
                                text.append(content)
                                reasoning.append(thought)
                                if visible is not None:
                                    visible.write(content)
                                    thoughts.write(thought)
                                    visible.flush()
                                    thoughts.flush()
                                content_guard.feed(content)
                                reasoning_guard.feed(thought)
                            if delta.finish_reason is not None:
                                finish = delta.finish_reason
                        if time.monotonic() - last_saved >= 1:
                            save("generating")
                            last_saved = time.monotonic()
                for handle in (raw, visible, thoughts):
                    if handle is not None:
                        handle.flush()
                        os.fsync(handle.fileno())
                if finish == "length":
                    raise ValueError("output_limit_reached")
                if not done or finish is None:
                    raise ValueError("stream_ended_without_completion")
                if not self.model_matches(request.body["model"], returned_model):
                    raise ValueError("returned_model_identity_mismatch")
                if finish != "stop" or not "".join(text).strip():
                    raise ValueError("incomplete_model_response")
                save("completed")
                return Completion(
                    "".join(text),
                    metadata(),
                    "".join(reasoning),
                )
        except KeyboardInterrupt:
            save("interrupted", "interrupted")
            raise
        except Exception as error:
            if isinstance(error, StreamGuardError):
                category, retryable = error.code, False
                stop_details = {
                    **error.details,
                    "stream_closed": True,
                    "provider_cancellation_confirmed": False,
                }
                if category == "manual_generation_stop":
                    manual_stop = stop_details
                else:
                    guard_failure = stop_details
            elif isinstance(error, HTTPError):
                # Gateways can fail after the backend accepted generation work.
                rejected = error.code < 500 and error.code != 408
                category = "http_" + str(error.code)
                retryable = error.code in TRANSIENT_HTTP
                retry_after = retry_after_seconds(
                    error.headers.get("Retry-After") if error.headers else None
                )
                try:
                    payload = json.loads(error.read(128 * 1024))
                    if isinstance(payload, dict):
                        provider_error = self.safe_error(payload)
                except (ValueError, OSError):
                    pass
                error.close()
            elif isinstance(error, (TimeoutError, URLError, OSError, HTTPException)):
                classified = classify_transport(error)
                category = classified["category"]
                transport_error = {
                    **classified, "exception_type": type(error).__name__,
                    "operation": "network" if network_io else "local",
                }
                if timeout_scope is not None:
                    transport_error["timeout_scope"] = timeout_scope
                # File-writing failures must never cause another paid request.
                retryable = classified["retryable"] and (
                    network_io or isinstance(
                        error, (TimeoutError, URLError, HTTPException, ConnectionError, socket.gaierror)
                    )
                )
            elif (
                isinstance(error, ValueError)
                and error.args
                and isinstance(error.args[0], str)
                and error.args[0]
                in {
                    "invalid_tokenization",
                    "remaining_context_budget_requires_endpoint_tokenization",
                    "prompt_exceeds_context_no_truncation",
                    "prompt_and_output_budget_exceed_context_no_truncation",
                    "expected_event_stream",
                    "oversized_stream_event",
                    "endpoint_stream_error",
                    "invalid_stream_usage",
                    "invalid_stream_choices",
                    "unexpected_multiple_completions",
                    "invalid_stream_delta",
                    "unexpected_stream_content_type",
                    "stream_ended_without_completion",
                    "returned_model_identity_mismatch",
                    "output_limit_reached",
                    "incomplete_model_response",
                }
            ):
                category = error.args[0]
            else:
                category = "endpoint_" + type(error).__name__
            if finish == "length":
                # A timeout/EOF after a known length finish must not replay the budget.
                category, retryable = "output_limit_reached", False
            elif category == "endpoint_stream_error" and provider_error:
                code = provider_error.get("code")
                retryable = code in TRANSIENT_HTTP or str(code) in {
                    str(value) for value in TRANSIENT_HTTP
                }
                # The provider explicitly failed this response; billing/remote work
                # can remain unknown, but this differs from a silent connection loss.
                provider_failed = True
            elif category == "stream_ended_without_completion":
                retryable = True
            save(
                "incomplete" if category == "output_limit_reached" else "failed",
                category,
            )
            raise CompletionFailure(
                category,
                [{"attempt": attempt, "category": category, "retryable": retryable}]
                if submitted
                else [],
                text="".join(text),
                metadata=metadata(),
            ) from None
