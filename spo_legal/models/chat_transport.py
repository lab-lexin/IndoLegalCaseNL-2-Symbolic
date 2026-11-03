"""Shared one-attempt chat/SSE transport with durable partial-response evidence."""

from __future__ import annotations

import contextlib
import json
import os
import time
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import uuid4

from .contracts import Completion, CompletionFailure, PreparedRequest
from .transport import classify_transport


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def write_status(path: Path, value: dict) -> None:
    temporary = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as handle:
            handle.write((json.dumps(value, indent=2, allow_nan=False) + "\n").encode())
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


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

    def model_matches(self, requested: str, returned: str | None) -> bool:
        return returned == requested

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
        started = time.monotonic()
        text, reasoning = [], []
        usage, finish, returned_model, first_output = None, None, None, None
        done, events, prompt_check = False, 0, {"status": "not_supported_by_connection"}
        submitted = False
        rejected = False
        upstream_provider = response_id = router_metadata = provider_error = None
        transport = None
        if artifact_dir is not None:
            transport = artifact_dir / "transport"
            transport.mkdir(exist_ok=False)
        state = {"status": "preparing", "attempt": 1, "automatic_retry": False}

        def metadata():
            return {
                "provider": self.provider,
                "model_called": submitted,
                "request_state": (
                    "completed"
                    if done and finish is not None
                    else "rejected"
                    if rejected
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
                "finish_reason": finish,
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
                write_status(transport / "progress.json", state)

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
                    with self.open(
                        "/tokenize", json.dumps(body).encode(), min(self.timeout, 60)
                    ) as response:
                        tokenization = json.loads(response.read(4 * 1024 * 1024))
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
                    if (
                        count + request.body["max_tokens"]
                        > self.connection["context_capacity"]
                    ):
                        raise ValueError(
                            "prompt_and_output_budget_exceed_context_no_truncation"
                        )
                remaining = self.timeout - (time.monotonic() - started)
                if remaining <= 0:
                    raise TimeoutError
                idle = min(self.connection["idle_timeout_seconds"], remaining)
                last_saved = time.monotonic()
                save("generating")
                submitted = True
                with self.open(
                    "/chat/completions", request.encoded_body, idle
                ) as response:
                    if "text/event-stream" not in response.headers.get(
                        "Content-Type", ""
                    ):
                        raise ValueError("expected_event_stream")
                    while True:
                        if time.monotonic() - started > self.timeout:
                            raise TimeoutError
                        line = response.readline(4 * 1024 * 1024 + 1)
                        if not line:
                            break
                        if raw is not None:
                            raw.write(line)
                            raw.flush()
                        if len(line) > 4 * 1024 * 1024:
                            raise ValueError("oversized_stream_event")
                        if not line.startswith(b"data:"):
                            continue
                        data = line[5:].strip()
                        if data == b"[DONE]":
                            done = True
                            break
                        chunk = json.loads(data)
                        if not isinstance(chunk, dict):
                            raise ValueError("endpoint_stream_error")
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
                        choices = chunk.get("choices", [])
                        if not isinstance(choices, list):
                            raise ValueError("invalid_stream_choices")
                        for choice in choices:
                            if (
                                not isinstance(choice, dict)
                                or choice.get("index", 0) != 0
                            ):
                                raise ValueError("unexpected_multiple_completions")
                            delta = choice.get("delta") or {}
                            if not isinstance(delta, dict):
                                raise ValueError("invalid_stream_delta")
                            content = delta.get("content") or ""
                            thought = (
                                delta.get("reasoning")
                                or delta.get("reasoning_content")
                                or ""
                            )
                            if not isinstance(content, str) or not isinstance(
                                thought, str
                            ):
                                raise ValueError("unexpected_stream_content_type")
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
                            if choice.get("finish_reason") is not None:
                                finish = choice["finish_reason"]
                        if time.monotonic() - last_saved >= 1:
                            save("generating")
                            last_saved = time.monotonic()
                for handle in (raw, visible, thoughts):
                    if handle is not None:
                        handle.flush()
                        os.fsync(handle.fileno())
                if not done or finish is None:
                    raise ValueError("stream_ended_without_completion")
                if not self.model_matches(request.body["model"], returned_model):
                    raise ValueError("returned_model_identity_mismatch")
                if finish != "stop" or not "".join(text).strip():
                    category = (
                        "output_limit_reached"
                        if finish == "length"
                        else "incomplete_model_response"
                    )
                    raise ValueError(category)
                save("completed")
                return Completion(
                    "".join(text),
                    {**metadata(), "attempts": [{"attempt": 1, "status": "completed"}]},
                    "".join(reasoning),
                )
        except KeyboardInterrupt:
            save("interrupted", "interrupted")
            raise
        except Exception as error:
            if isinstance(error, HTTPError):
                # Gateways can fail after the backend accepted generation work.
                rejected = error.code < 500 and error.code != 408
                category = "http_" + str(error.code)
                try:
                    payload = json.loads(error.read(128 * 1024))
                    if isinstance(payload, dict):
                        provider_error = self.safe_error(payload)
                except (ValueError, OSError):
                    pass
                error.close()
            elif isinstance(error, (TimeoutError, URLError, OSError, HTTPException)):
                category = classify_transport(error)["category"]
            elif (
                isinstance(error, ValueError)
                and error.args
                and isinstance(error.args[0], str)
                and error.args[0]
                in {
                    "invalid_tokenization",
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
            save(
                "incomplete" if category == "output_limit_reached" else "failed",
                category,
            )
            raise CompletionFailure(
                category,
                [{"attempt": 1, "category": category, "retryable": False}]
                if submitted
                else [],
                text="".join(text),
                metadata=metadata(),
            ) from None
