"""Gemini-specific credentials and stage model-name configuration."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from ....errors import InputError


@dataclass(frozen=True)
class Settings:
    api_keys: tuple[str, ...] = field(repr=False)
    translator_model: str | None = None
    verbalizer_model: str | None = None


def model_name(value: str | None) -> str | None:
    if not value:
        return None
    normalized = value.strip().removeprefix("models/")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", normalized):
        raise InputError("invalid_model_name")
    return normalized


def load_settings(
    env_file: Path | None = None,
    translator_model: str | None = None,
    verbalizer_model: str | None = None,
    *,
    environ: dict[str, str] | None = None,
    verbalizer_enabled: bool = True,
) -> Settings:
    """Read explicit settings; skip unused verbalizer names for translation-only runs."""
    values: dict[str, str] = {}
    if env_file is not None:
        try:
            lines = env_file.read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeError):
            raise InputError("env_file_unavailable") from None
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            line = line.removeprefix("export ")
            key, separator, value = line.partition("=")
            if not separator or not re.fullmatch(
                r"[A-Za-z_][A-Za-z0-9_]*", key.strip()
            ):
                raise InputError("unsupported_env_file_syntax")
            value = value.strip()
            if value.startswith(("'", '"')):
                if len(value) < 2 or value[-1] != value[0]:
                    raise InputError("unsupported_env_file_syntax")
                value = value[1:-1]
            else:
                value = re.split(r"\s+#", value, maxsplit=1)[0].rstrip()
            values[key.strip()] = value
    process = os.environ if environ is None else environ
    values.update(process)
    # A process-level singular key also overrides an env-file plural key.
    if "GEMINI_API_KEYS" in process:
        raw_keys = process.get("GEMINI_API_KEYS") or process.get("GEMINI_API_KEY", "")
    elif "GEMINI_API_KEY" in process:
        raw_keys = process["GEMINI_API_KEY"]
    else:
        raw_keys = values.get("GEMINI_API_KEYS") or values.get("GEMINI_API_KEY", "")
    keys = tuple(
        dict.fromkeys(item.strip() for item in raw_keys.split(",") if item.strip())
    )
    if not keys:
        raise InputError("missing_api_key")
    fallback = values.get("NL2LEGAL_MODEL")
    return Settings(
        keys,
        model_name(translator_model or values.get("SPO_TRANSLATOR_MODEL") or fallback),
        model_name(verbalizer_model or values.get("SPO_VERBALIZER_MODEL") or fallback)
        if verbalizer_enabled
        else None,
    )
