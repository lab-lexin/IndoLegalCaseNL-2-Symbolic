"""Read only an explicitly selected env file; process settings take precedence."""

from __future__ import annotations

import os
import re
from pathlib import Path

from spo_legal.errors import InputError


def explicit_environment(
    env_file: Path | None, environ: dict[str, str] | None = None
) -> dict[str, str]:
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
            key, separator, value = line.removeprefix("export ").partition("=")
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
    values.update(os.environ if environ is None else environ)
    return values
