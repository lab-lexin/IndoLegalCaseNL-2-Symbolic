"""Credential-safe transport categories and actionable failure explanations."""

from __future__ import annotations

import errno
import socket
import ssl
from typing import Any
from urllib.error import URLError


def failure_hint(category: str) -> str:
    """Use static guidance without incorporating external exception text."""
    hints = {
        "connection_refused": "The server or proxy refused the connection. Check endpoint and proxy settings before retrying.",
        "dns_failure": "Name resolution failed. Check DNS and proxy settings, then retry.",
        "tls_certificate_failure": "TLS certificate verification failed. Check certificate trust and proxy settings; keep TLS verification enabled.",
        "tls_failure": "The TLS handshake failed. Check TLS and proxy settings before retrying.",
        "timeout": "The request timed out. Check connectivity, retry later, or use the documented bounded timeout option.",
        "network_unreachable": "The network route is unreachable. Check network connectivity and proxy settings.",
        "transport_failure": "The request failed before an HTTP response. Check network connectivity and proxy settings.",
        "invalid_request": "The request or proxy configuration is invalid. Check the saved request and configuration without exposing credentials.",
        "missing_api_key": "Supply GEMINI_API_KEY or GEMINI_API_KEYS through the process environment or an explicit --env-file.",
        "missing_model": "Configure stage model names or pass the documented model options explicitly.",
        "incompatible_run_modes": "Choose translation-only or standalone verbalization; these modes cannot be combined. Use run for translation followed by reconstruction.",
        "invalid_temperature": "Use a finite --temperature value from 0 to 2; the default is 1.0.",
        "invalid_reference_corrections": "Use --reference-corrections 0 to disable correction, 1 for one attempt, or 2 for at most two attempts (default).",
        "invalid_reference_edits": "The proposed repair has invalid fields or exceeds the permitted edit scope. Inspect 03_corrections/<attempt>/edits_validation.json and the raw response; no candidate was accepted.",
        "invalid_reference_edits_json": "The correction response could not be parsed as JSON edits. Inspect its response.txt and edits_validation.json; reconstruction did not run.",
        "empty_reference_correction": "The correction removed every statement and was rejected. Inspect the retained original and corrected cores; reconstruction did not run.",
        "correction_changed_unaffected_content": "Reference correction removed an existing ID/label or rewrote an unaffected record. Inspect its preservation report and retained attempts; reconstruction did not run.",
        "http_400": "The provider rejected the request. Check the saved request format and the model's support for the selected output mode.",
        "http_401": "The provider rejected authentication. Check the explicitly configured API credentials.",
        "http_403": "The provider denied this request. Check API/project access and the requested model's availability.",
        "http_429": "The provider rate or quota limit was reached. Check quota and retry later.",
        "invalid_representation": "Inspect run.json, 02_translation/validation.json (or 01_inputs/validation.json for a supplied core), and 03_corrections/<attempt>/validation.json. Each enabled correction is separately recorded; invalid output never enters the verbalizer.",
        "invalid_representation_json": "Inspect the retained stage raw output and validation report. The output could not be parsed as the required JSON core.",
    }
    if category in hints:
        return hints[category]
    if category.startswith("http_"):
        return "The provider returned an HTTP error. Inspect the saved request and configured API/model access; no fallback was attempted."
    return "Inspect failure.json and the retained stage artifacts, then correct the recorded input or configuration before rerunning."


def classify_transport(error: BaseException) -> dict[str, Any]:
    """Unwrap urllib causes using only known types and numeric error codes."""
    cause = error
    seen: set[int] = set()
    while isinstance(cause, URLError) and id(cause) not in seen:
        seen.add(id(cause))
        reason = cause.reason
        if not isinstance(reason, BaseException):
            break
        cause = reason

    # Exception strings and args can include URLs, proxy passwords, or headers.
    details: dict[str, int] = {}
    for attribute in ("errno", "winerror", "verify_code"):
        value = getattr(cause, attribute, None)
        if type(value) is int:
            details[attribute] = value
    codes = {details[name] for name in ("errno", "winerror") if name in details}

    category, retryable = "transport_failure", True
    if isinstance(cause, ssl.SSLCertVerificationError):
        category, retryable = "tls_certificate_failure", False
    elif isinstance(cause, ssl.SSLError):
        category, retryable = "tls_failure", False
    elif isinstance(cause, (TimeoutError, socket.timeout)) or codes & {
        errno.ETIMEDOUT,
        10060,
    }:
        category = "timeout"
    elif isinstance(cause, socket.gaierror):
        category, retryable = (
            "dns_failure",
            details.get("errno") == getattr(socket, "EAI_AGAIN", None),
        )
    elif isinstance(cause, ConnectionRefusedError) or codes & {
        errno.ECONNREFUSED,
        10061,
    }:
        # Refused endpoints/proxies do not improve by rotating keys or models.
        category, retryable = "connection_refused", False
    elif codes & {
        errno.ENETUNREACH,
        errno.EHOSTUNREACH,
        errno.ENETDOWN,
        10050,
        10051,
        10065,
    }:
        category, retryable = "network_unreachable", False
    elif isinstance(cause, ValueError):
        category, retryable = "invalid_request", False
    return {"category": category, "retryable": retryable, **details}
