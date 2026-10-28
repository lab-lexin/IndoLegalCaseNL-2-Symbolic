"""Compatibility imports for existing diagnostic callers; implementation lives in serving."""

from ...serving.environment import (
    PINNED_TORCH as PINNED_TORCH,
)
from ...serving.environment import (
    PINNED_VLLM as PINNED_VLLM,
)
from ...serving.environment import (
    install as install,
)
