"""Explicit translation-system selection; unimplemented systems cannot be selected."""

from __future__ import annotations

from ..errors import InputError
from .contracts import TranslationSystem
from .direct.system import DirectTranslationSystem
from .staged.system import StagedTranslationSystem

_SYSTEMS = {"direct": DirectTranslationSystem, "staged": StagedTranslationSystem}
TRANSLATION_SYSTEMS = tuple(_SYSTEMS)


def get_translation_system(name: str) -> TranslationSystem:
    factory = _SYSTEMS.get(name)
    if factory is None:
        raise InputError("unknown_translation_system")
    return factory()
