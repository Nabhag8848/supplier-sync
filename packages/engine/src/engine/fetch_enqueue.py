from __future__ import annotations

import httpx
from supplier.models import SupplierIngestMessage, SupplierProduct
from supplier_queue import PgmqQueue

from engine.settings import EngineSettings

SEARCH_PATH = "/v1/products/search"


async def fetch_and_enqueue(
    *,
    settings: EngineSettings,
    http: httpx.AsyncClient,
    queue: PgmqQueue,
) -> None:
    """Paginate supplier search and enqueue one PGMQ message per catalog row."""
    page_token: str | None = None
    while True:
        params: dict[str, object] = {"page_size": settings.page_size}
        if page_token is not None:
            params["page_token"] = page_token

        response = await http.get(SEARCH_PATH, params=params)
        body = response.json()
        for item in body["items"]:
            product = SupplierProduct.model_construct(**item)
            message = SupplierIngestMessage.from_search_item(
                supplier_id=settings.supplier_id,
                item=product,
            )
            await queue.send_ingest(message)

        page_token = body.get("next_page_token")
        if page_token is None:
            break


__all__ = ["SEARCH_PATH", "fetch_and_enqueue"]