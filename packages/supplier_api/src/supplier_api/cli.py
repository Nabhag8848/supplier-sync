"""Console entry points for the mock ``supplier_api`` package."""

from __future__ import annotations

import os
import subprocess
import sys

_FASTAPI_ENTRYPOINT = "supplier_api.main:app"


def dev() -> None:
    """Run FastAPI in development mode; port from ``SUPPLIER_API_PORT`` (default 8001)."""
    port = os.environ.get("SUPPLIER_API_PORT", "8001")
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