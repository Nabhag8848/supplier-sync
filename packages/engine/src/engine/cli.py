"""Console entry points for the ``engine`` package."""

from __future__ import annotations

import asyncio

from engine.run import serve


def dev() -> None:
    """Run the import engine (supplier fetch → PGMQ enqueue)."""
    asyncio.run(serve())


__all__ = ["dev"]