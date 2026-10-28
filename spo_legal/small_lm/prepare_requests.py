"""Compatibility entry point for the direct-prompt diagnostic exporter."""

from ..execution.prepare_requests import main as main
from ..execution.prepare_requests import prepare_requests as prepare_requests

if __name__ == "__main__":
    raise SystemExit(main())
