from __future__ import annotations

import httpx
from supplier.models import SupplierIngestMessage, SupplierProduct
from supplier_queue import PgmqQueue

from engine.settings import EngineSettings

SEARCH_PATH = "/v1/products/search"


def log_enqueued(*, msg_id: int, message: SupplierIngestMessage) -> None:
    product = message.product
    line = (
        f"enqueued msg_id={msg_id} supplier_id={message.supplier_id} "
        f"product_id={product.id} name={product.name!r}"
    )
    print(line, flush=True)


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
            # Coerce JSON scalars to model field types (enums, Decimal, datetime) before
            # model_dump in send_ingest; worker still owns skip/business validation.
            product = SupplierProduct.model_validate(item)
            message = SupplierIngestMessage.from_search_item(
                supplier_id=settings.supplier_id,
                item=product,
            )
            msg_id = await queue.send_ingest(message)
            log_enqueued(msg_id=msg_id, message=message)

        page_token = body.get("next_page_token")
        if page_token is None:
            break


__all__ = ["SEARCH_PATH", "fetch_and_enqueue", "log_enqueued"]