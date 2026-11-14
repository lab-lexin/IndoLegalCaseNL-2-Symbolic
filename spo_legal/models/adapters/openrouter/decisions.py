"""Non-streaming OpenRouter Decisions transport, separate from chat completion."""

from __future__ import annotations

import hashlib
import json
from http.client import HTTPException
from pathlib import Path
from threading import Lock
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from spo_legal.config_values import unique_fields
from spo_legal.errors import InputError
from spo_legal.models.contracts import CompletionFailure, validate_request_timeout
from spo_legal.models.environment import explicit_environment
from spo_legal.models.retry import BACKOFF_SECONDS, TRANSIENT_HTTP, retry_after_seconds
from spo_legal.models.adapters.openrouter.settings import load_connection
from spo_legal.storage import atomic_json, atomic_write


def _invalid_constant(value):
    raise ValueError("non_finite_json_number")


def _counter(value):
    return value if type(value) is int and value >= 0 else None


class OpenRouterDecisions:
    provider = "openrouter"

    def __init__(self, connection_file: Path, *, env_file: Path | None, model: str, timeout: float):
        validate_request_timeout(timeout, maximum=86400)
        self.connection = load_connection(connection_file, api="decisions")
        self.model, self.env_file, self.timeout = model, env_file, timeout
        self._key = None
        self._lock = Lock()

    @property
    def request_policy(self):
        return {
            "backend": "openrouter_decisions", "model_role": "judge",
            "endpoint": self.connection["base_url"] + "/decisions",
            "request_timeout_seconds": self.timeout,
            "retry_policy": self.connection["retry"],
            "upstream_preferences": self.connection["provider"],
            "accepted_model_aliases": self.connection["model_aliases"],
            "connection_sha256": self.connection["configuration_sha256"],
        }

    def configure(self):
        """Read credentials only when an authorized request is about to run."""
        with self._lock:
            if self._key is None:
                key = explicit_environment(self.env_file).get(self.connection["api_key_env"])
                if not key:
                    raise InputError("missing_endpoint_api_key")
                self._key = key

    def prepare(self, *, state: dict, questions: dict) -> dict:
        return {"model": self.model, "state": state, "questions": questions,
                "provider": self.connection["provider"]}

    def decide(self, body: dict, *, artifact_dir: Path) -> tuple[dict, dict]:
        """Retain raw attempts; never retry uncertain network termination or bad answers."""
        self.configure()
        encoded = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        attempts = []
        started = monotonic()
        policy = self.connection["retry"]
        for number in range(1, policy["max_attempts"] + 1):
            directory = artifact_dir / "transport" / f"attempt_{number:02d}"
            directory.mkdir(parents=True, exist_ok=False)
            attempt = {"attempt": number, "request_state": "uncertain"}
            attempts.append(attempt)
            atomic_json(directory / "metadata.json", attempt)
            request = Request(self.request_policy["endpoint"], data=encoded, headers={
                "Authorization": "Bearer " + self._key,
                "Content-Type": "application/json", "Accept": "application/json",
            }, method="POST")
            category = "decisions_response_invalid"
            response_metadata = {}
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    raw = response.read()
                    status = response.status
                atomic_write(directory / "response.txt", raw)
                atomic_write(artifact_dir / "response.txt", raw)
                attempt.update(http_status=status, request_state="completed")
                value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                                   parse_constant=_invalid_constant)
                if not isinstance(value, dict) or "error" in value:
                    raise ValueError("invalid_decisions_envelope")
                atomic_json(artifact_dir / "response.json", value)
                usage = value.get("usage", {})
                if not isinstance(usage, dict):
                    usage = {}
                inputs, outputs = _counter(usage.get("input_tokens")), _counter(usage.get("output_tokens"))
                normalized = {
                    "input_tokens": inputs, "output_tokens": outputs,
                    "total_tokens": inputs + outputs if inputs is not None and outputs is not None else None,
                    "cached_input_tokens": _counter(usage.get("cached_input_tokens")),
                    "thinking_tokens": 0,
                }
                returned = value.get("model")
                response_metadata = {
                    "provider": self.provider, "model_called": True, "request_state": "completed",
                    "requested_model": self.model, "returned_model": returned,
                    "upstream_provider": value.get("provider"), "response_id": value.get("id"),
                    "attempts": attempts, "normalized_usage": normalized, "usage": usage,
                    "elapsed_seconds": round(monotonic() - started, 3),
                    "request_sha256": hashlib.sha256(encoded).hexdigest(),
                }
                accepted = [self.model, *self.connection["model_aliases"].get(self.model, [])]
                if returned not in accepted:
                    category = "decisions_model_mismatch"
                    raise ValueError("unexpected_model")
                atomic_json(directory / "metadata.json", attempt)
                return value, response_metadata
            except HTTPError as error:
                attempt.update(http_status=error.code, request_state="completed")
                try:
                    atomic_write(directory / "response.txt", error.read())
                except (OSError, HTTPException):
                    attempt["error_body_unavailable"] = True
                finally:
                    error.close()
                atomic_json(directory / "metadata.json", attempt)
                delay = retry_after_seconds(error.headers.get("Retry-After"))
                if error.code in TRANSIENT_HTTP | {529} and number < policy["max_attempts"]:
                    sleep(min(delay if delay is not None else BACKOFF_SECONDS[number - 1],
                              policy["max_retry_after_seconds"]))
                    continue
                category = "decisions_http_error"
            except (URLError, TimeoutError, ConnectionError, OSError, HTTPException):
                category = "decisions_network_error"
            except (ValueError, TypeError, UnicodeError, RecursionError, InputError):
                pass
            atomic_json(directory / "metadata.json", attempt)
            raise CompletionFailure(category, attempts, metadata={**response_metadata,
                "provider": self.provider, "model_called": True,
                "request_state": attempt["request_state"],
                "elapsed_seconds": round(monotonic() - started, 3),
            }) from None
        raise AssertionError("retry_policy_allows_no_attempt")
