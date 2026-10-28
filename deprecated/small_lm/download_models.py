"""Retained download command; checkpoint acquisition now belongs to serving."""

from ..serving.download_models import main

if __name__ == "__main__":
    raise SystemExit(main())
