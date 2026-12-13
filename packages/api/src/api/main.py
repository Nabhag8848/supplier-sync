from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from db.client import create_supabase_bypass_rls_async_client
from db.settings import DbSettings
from fastapi import FastAPI

from api.routers import product


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = DbSettings()
    app.state.supabase = await create_supabase_bypass_rls_async_client(settings)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="api", lifespan=lifespan)
    app.include_router(product.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()