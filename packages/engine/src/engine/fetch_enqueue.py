from __future__ import annotations

import httpx
from supplier.models import SupplierIngestMessage, SupplierProduct
from supplier_queue import PgmqQueue

from engine.settings import EngineSettings
from engine.supplier_http import SupplierSearchFetcher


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
    fetcher = SupplierSearchFetcher(http)
    page_token: str | None = None

    while True:
        params: dict[str, object] = {"page_size": settings.page_size}
        if page_token is not None:
            params["page_token"] = page_token

        response = await fetcher.fetch_page(params)
        body = response.json()
        page_messages: list[SupplierIngestMessage] = []
        for item in body["items"]:
            product = SupplierProduct.model_validate(item)
            page_messages.append(
                SupplierIngestMessage.from_search_item(
                    supplier_id=settings.supplier_id,
                    item=product,
                ),
            )
        msg_ids = await queue.send_ingest_batch(page_messages)
        for msg_id, message in zip(msg_ids, page_messages, strict=True):
            log_enqueued(msg_id=msg_id, message=message)

        page_token = body.get("next_page_token")
        if page_token is None:
            break