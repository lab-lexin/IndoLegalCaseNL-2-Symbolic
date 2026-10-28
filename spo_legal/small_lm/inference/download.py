"""Compatibility imports for existing diagnostic callers; implementation lives in serving."""

from ...serving.download import (
    _ProgressLog as _ProgressLog,
)
from ...serving.download import (
    download as download,
)
