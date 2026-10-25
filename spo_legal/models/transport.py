"""Shared urllib failure classification without exposing credentials."""

from __future__ import annotations

import errno
import socket
import ssl
from typing import Any
from urllib.error import URLError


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
