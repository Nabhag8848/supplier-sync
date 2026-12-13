from __future__ import annotations

import asyncio
import signal

from db.client import create_supabase_bypass_rls_async_client
from db.settings import DbSettings
from supplier_queue import PgmqQueue

from db.repositories import ProductRepository
from worker.settings import WorkerSettings, get_worker_settings
from worker.tick import poll_once


async def serve(*, settings: WorkerSettings | None = None) -> None:
    """Poll PGMQ until SIGINT/SIGTERM."""
    resolved = settings or get_worker_settings()
    client = await create_supabase_bypass_rls_async_client(DbSettings())
    queue = PgmqQueue(client)
    product_repo = ProductRepository(client)

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    while not stop.is_set():
        handled = await poll_once(
            settings=resolved,
            queue=queue,
            product_repo=product_repo,
        )
        if handled == 0:
            try:
                await asyncio.wait_for(stop.wait(), timeout=resolved.poll_interval_seconds)
            except TimeoutError:
                pass


__all__ = ["serve"]