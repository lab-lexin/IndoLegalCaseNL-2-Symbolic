"""Shared prompt records, resource loading and readable formatting."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from importlib import resources
from typing import Any

from spo_legal.errors import InputError

PROMPT_STYLES = ("zero-shot", "few-shot")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_resource(package: str, name: str) -> bytes:
    """Read a resource owned by the calling component."""
    try:
        return resources.files(package).joinpath("prompt_templates", name).read_bytes()
    except (OSError, ModuleNotFoundError):
        raise InputError("prompt_resource_unavailable") from None


def load_template(package: str, name: str) -> tuple[str, str]:
    """Read the installed Markdown resource and return its text and byte hash."""
    raw = read_resource(package, name)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        raise InputError("invalid_prompt_resource") from None
    if not text.strip():
        raise InputError("empty_prompt_resource")
    return text, hashlib.sha256(raw).hexdigest()


def json_block(data: Any) -> str:
    return (
        "```json\n"
        + json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
        + "\n```"
    )


@dataclass(frozen=True)
class CompiledPrompt:
    """System instructions and user data kept separate for the selected model adapter."""

    instructions: str
    user_payload: str
    version: str
    template_sha256: str
    style: str | None = None
    example_ids: tuple[str, ...] = ()
    examples_sha256: str | None = None
    example_hashes: tuple[tuple[str, str], ...] = ()
    schema_version: str | None = None
    response_schema: dict[str, Any] | None = None
    response_contract: str | None = None

    def readable(self) -> str:
        """Human inspection artifact; the API receives the two fields separately."""
        return (
            "# System instructions\n\n"
            + self.instructions.rstrip()
            + "\n\n# User payload\n\n"
            + self.user_payload
        )

    def metadata(self) -> dict[str, Any]:
        metadata = {
            "version": self.version,
            "schema_version": self.schema_version,
            "sha256": digest(self.readable()),
            "system_sha256": digest(self.instructions),
            "user_sha256": digest(self.user_payload),
            "template_sha256": self.template_sha256,
            "prompt_style": self.style,
            "example_ids": list(self.example_ids),
            "examples_sha256": self.examples_sha256,
            "example_hashes": dict(self.example_hashes),
        }
        if self.response_contract is not None:
            metadata["response_contract"] = self.response_contract
        return metadata


def prompt_text(instructions: str, data: Any) -> str:
    """Readable inspection helper; never used as an API role."""
    return (
        "# System instructions\n\n"
        + instructions.rstrip()
        + "\n\n# User payload\n\n"
        + json_block(data)
        + "\n"
    )
