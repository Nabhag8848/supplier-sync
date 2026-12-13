from fastapi import FastAPI

from supplier_api.routers import health, search


def create_app() -> FastAPI:
    app = FastAPI(title="supplier-api", description="Mock external supplier")
    app.include_router(health.router)
    app.include_router(search.router)
    return app


app = create_app()