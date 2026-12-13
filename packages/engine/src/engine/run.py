from __future__ import annotations

import asyncio
import signal

import httpx
from apscheduler.executors.asyncio import AsyncIOExecutor
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from supplier_queue import PgmqQueue

from engine.fetch_enqueue import fetch_and_enqueue
from engine.settings import EngineSettings, get_engine_settings
from engine.supplier_http import SupplierError, SupplierUnavailableExceeded


async def serve(*, settings: EngineSettings | None = None) -> None:
    """Run fetch→enqueue on an interval until SIGINT/SIGTERM."""
    resolved = settings or get_engine_settings()
    async with httpx.AsyncClient(base_url=resolved.supplier_base_url.rstrip("/")) as http:
        queue = await PgmqQueue.connect()

        async def tick() -> None:
            try:
                await fetch_and_enqueue(settings=resolved, http=http, queue=queue)
            except SupplierUnavailableExceeded as exc:
                print(f"supplier fetch incomplete: {exc}", flush=True)
            except SupplierError as exc:
                print(f"supplier fetch failed: {exc}", flush=True)
                raise

        scheduler = AsyncIOScheduler(
            executors={"default": AsyncIOExecutor()},
            job_defaults={
                "coalesce": True,
                "max_instances": 1,
            },
        )
        scheduler.add_job(
            tick,
            trigger=IntervalTrigger(seconds=resolved.import_interval_seconds),
            id="supplier_fetch_enqueue",
            replace_existing=True,
        )
        scheduler.start()
        await tick()

        stop = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, stop.set)
        await stop.wait()
        scheduler.shutdown(wait=False)


__all__ = ["serve"]