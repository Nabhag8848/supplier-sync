"""Console entry points for the ``worker`` package."""

from __future__ import annotations

import asyncio

from worker.run import serve


def dev() -> None:
    """Run the ingest worker (PGMQ read → print → archive)."""
    asyncio.run(serve())


__all__ = ["dev"]