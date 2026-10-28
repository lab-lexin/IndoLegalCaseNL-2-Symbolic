"""Owned-endpoint readiness, metrics and retained diagnostic requests; not the shared adapter."""

from __future__ import annotations

import json
import os
import stat
import time
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .records import EngineError, elapsed, encode_json, owned_identity, read_json
from .resources import parse_metrics


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Endpoint:
    """Connect only to the verified local supervisor's endpoint, never proxy credentials."""

    def __init__(self, server_run: Path, *, require_ready: bool = True):
        self.server_run = server_run.resolve()
        record = read_json(self.server_run / "server.json")
        if record.get("kind") != "spo_inference_server_v1" or not owned_identity(
            record.get("supervisor", {})
        ):
            raise EngineError("server_supervisor_identity_unverified")
        if require_ready and record.get("status") != "ready":
            raise EngineError("server_not_ready")
        info = read_json(self.server_run / "endpoint.json")
        parsed = urlparse(info["base_url"])
        if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or not parsed.port:
            raise EngineError("invalid_local_endpoint")
        key_file = Path(info["api_key_file"])
        attributes = key_file.stat()
        if attributes.st_uid != os.getuid() or stat.S_IMODE(attributes.st_mode) & 0o077:
            raise EngineError("credential_file_permissions_invalid")
        self._token = key_file.read_text(encoding="utf-8").strip()
        if not self._token:
            raise EngineError("empty_endpoint_credential")
        self.base_url = info["base_url"]
        self.root_url = self.base_url.removesuffix("/v1")
        self.model = info["model"]
        self.profile_sha256 = record["profile_sha256"]
        self.server_id = record["server_id"]
        self._opener = build_opener(ProxyHandler({}), NoRedirect())

    def open(self, path: str, body: dict | None = None, *, timeout: float = 5):
        request = Request(
            self.root_url + path,
            data=encode_json(body) if body is not None else None,
            headers={
                "Authorization": "Bearer " + self._token,
                "Content-Type": "application/json",
            },
        )
        try:
            return self._opener.open(request, timeout=timeout)
        except HTTPError as error:
            raise EngineError("endpoint_http_" + str(error.code)) from error
        except (OSError, URLError, HTTPException) as error:
            raise EngineError("endpoint_transport_failure") from error

    def json(self, path: str, body: dict | None = None, *, timeout: float = 5):
        with self.open(path, body, timeout=timeout) as response:
            try:
                return json.load(response)
            except (ValueError, UnicodeError) as error:
                raise EngineError("malformed_endpoint_json") from error

    def metrics(self) -> dict:
        with self.open("/metrics") as response:
            return parse_metrics(response.read(2 * 1024 * 1024).decode("utf-8"))

    def require_idle(self) -> None:
        values = self.metrics()
        counts = [
            values.get("vllm:num_requests_running"),
            values.get("vllm:num_requests_waiting"),
        ]
        if any(value is None for value in counts) or any(
            value != 0 for value in counts
        ):
            raise EngineError("server_idle_state_unconfirmed")

    def tokenize(self, body: dict) -> dict:
        result = self.json(
            "/tokenize",
            {
                "model": self.model,
                "messages": body["messages"],
                "add_generation_prompt": True,
                "chat_template_kwargs": body["chat_template_kwargs"],
            },
            timeout=60,
        )
        if type(result.get("count")) is not int or result["count"] < 1:
            raise EngineError("invalid_tokenization_response")
        return result

    def stream(self, body: dict, directory: Path, policy: dict, progress) -> dict:
        """One attempt only. A timeout never automatically submits another generation."""
        started, first_output = time.monotonic(), None
        text, reasoning, usage = [], [], None
        finish_reason, done, model = None, False, None
        chunks, content_characters, reasoning_characters = 0, 0, 0
        with (
            (directory / "response.sse").open("xb") as raw,
            (directory / "response.partial.txt").open("x", encoding="utf-8") as visible,
            (directory / "reasoning.partial.txt").open(
                "x", encoding="utf-8"
            ) as thoughts,
        ):
            with self.open(
                "/v1/chat/completions", body, timeout=policy["idle_timeout_seconds"]
            ) as response:
                while True:
                    if elapsed(started) > policy["timeout_seconds"]:
                        raise EngineError("request_total_deadline_exceeded")
                    try:
                        line = response.readline(4 * 1024 * 1024 + 1)
                    except (OSError, ValueError, HTTPException) as error:
                        raise EngineError("request_stream_interrupted") from error
                    if not line:
                        break
                    raw.write(line)
                    raw.flush()
                    if len(line) > 4 * 1024 * 1024:
                        raise EngineError("oversized_stream_event")
                    if not line.startswith(b"data:"):
                        continue
                    data = line[5:].strip()
                    if data == b"[DONE]":
                        done = True
                        break
                    try:
                        chunk = json.loads(data)
                    except ValueError as error:
                        raise EngineError("malformed_stream_event") from error
                    if not isinstance(chunk, dict) or "error" in chunk:
                        raise EngineError("endpoint_stream_error")
                    chunks += 1
                    model = chunk.get("model", model)
                    if chunk.get("usage") is not None:
                        usage = chunk["usage"]
                    for choice in chunk.get("choices", []):
                        if choice.get("index", 0) != 0:
                            raise EngineError("unexpected_multiple_completions")
                        delta = choice.get("delta") or {}
                        content = delta.get("content") or ""
                        thought = (
                            delta.get("reasoning")
                            or delta.get("reasoning_content")
                            or ""
                        )
                        if not isinstance(content, str) or not isinstance(thought, str):
                            raise EngineError("unexpected_stream_content_type")
                        if content or thought:
                            if first_output is None:
                                first_output = elapsed(started)
                            text.append(content)
                            reasoning.append(thought)
                            content_characters += len(content)
                            reasoning_characters += len(thought)
                            visible.write(content)
                            thoughts.write(thought)
                            visible.flush()
                            thoughts.flush()
                        if choice.get("finish_reason") is not None:
                            finish_reason = choice["finish_reason"]
                    progress(
                        {
                            "elapsed_seconds": elapsed(started),
                            "stream_events": chunks,
                            "first_output_seconds": first_output,
                            "content_characters": content_characters,
                            "reasoning_characters": reasoning_characters,
                            "usage": usage,
                        }
                    )
            for handle in (raw, visible, thoughts):
                handle.flush()
                os.fsync(handle.fileno())
        if not done or finish_reason is None:
            raise EngineError("stream_ended_without_completion")
        if model != self.model:
            raise EngineError("returned_model_identity_mismatch")
        content = "".join(text)
        return {
            "text": content,
            "reasoning": "".join(reasoning),
            "usage": usage,
            "returned_model": model,
            "finish_reason": finish_reason,
            "complete": finish_reason == "stop" and bool(content.strip()),
            "wall_seconds": elapsed(started),
            "first_output_seconds": first_output,
            "stream_events": chunks,
        }
