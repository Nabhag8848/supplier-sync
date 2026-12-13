"""Console entry points for the ``api`` package."""

from __future__ import annotations

import os
import subprocess
import sys

_FASTAPI_ENTRYPOINT = "api.main:app"


def dev() -> None:
    """Run FastAPI in development mode; port from ``API_PORT`` (default 8000)."""
    port = os.environ.get("API_PORT", "8000")
    cmd = [
        sys.executable,
        "-m",
        "fastapi",
        "dev",
        "--port",
        port,
        "--entrypoint",
        _FASTAPI_ENTRYPOINT,
    ]
    raise SystemExit(subprocess.call(cmd))