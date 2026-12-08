"""Bounded transport retry policy; representation failures never enter this layer."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from spo_legal.errors import InputError

# 520-524: Cloudflare-fronted providers (origin error/down/unreachable/timeout).
TRANSIENT_HTTP = {408, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524}
BACKOFF_SECONDS = (5, 15)
MAX_RETRY_AFTER_SECONDS = 60


def retry_policy(value: object, *, default_attempts: int) -> dict:
    """Allow one initial request and at most two technical retries."""
    if value is None:
        value = {}
    if not isinstance(value, dict) or value.keys() - {"max_attempts"}:
        raise InputError("invalid_transport_retry_policy")
    attempts = value.get("max_attempts", default_attempts)
    if type(attempts) is not int or not 1 <= attempts <= 3:
        raise InputError("invalid_transport_retry_policy")
    return {
        "max_attempts": attempts,
        "backoff_seconds": list(BACKOFF_SECONDS),
        "max_retry_after_seconds": MAX_RETRY_AFTER_SECONDS,
    }


def retry_after_seconds(value: str | None) -> float | None:
    """Read delta seconds or an HTTP date without retaining response headers."""
    if not value:
        return None
    try:
        seconds = float(value)
    except ValueError:
        try:
            date = parsedate_to_datetime(value)
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
            seconds = (date - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            return None
    return max(0, seconds) if math.isfinite(seconds) else None
