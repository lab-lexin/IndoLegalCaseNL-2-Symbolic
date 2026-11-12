"""Explicit translation-system selection; unimplemented systems cannot be selected."""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.translation.contracts import TranslationSystem
from spo_legal.translation.direct.system import DirectTranslationSystem
from spo_legal.translation.direct.compiled import DirectCompiledTranslationSystem
from spo_legal.translation.staged.system import StagedTranslationSystem

_SYSTEMS = {
    "direct": DirectTranslationSystem,
    "direct_compiled": DirectCompiledTranslationSystem,
    "staged": StagedTranslationSystem,
}
TRANSLATION_SYSTEMS = tuple(_SYSTEMS)


def get_translation_system(name: str) -> TranslationSystem:
    factory = _SYSTEMS.get(name)
    if factory is None:
        raise InputError("unknown_translation_system")
    return factory()
