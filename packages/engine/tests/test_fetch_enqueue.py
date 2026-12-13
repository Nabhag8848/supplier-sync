from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

import httpx
import pytest
from engine.fetch_enqueue import fetch_and_enqueue
from engine.settings import EngineSettings
from engine.supplier_http import SupplierUnavailableExceeded
from supplier.models import SupplierIngestMessage


@dataclass
class FakeQueue:
    sent: list[SupplierIngestMessage] = field(default_factory=list)

    async def send_ingest_batch(self, messages: list[SupplierIngestMessage]) -> list[int]:
        start = len(self.sent) + 1
        self.sent.extend(messages)
        return list(range(start, start + len(messages)))


@pytest.mark.asyncio
async def test_fetch_and_enqueue_paginates_and_maps_supplier_id(
    capsys: pytest.CaptureFixture[str],
) -> None:
    supplier_id = UUID("c9a0e840-0e29-41d4-a716-446655440001")
    settings = EngineSettings(
        supplier_id=supplier_id,
        supplier_base_url="http://supplier.test",
        page_size=2,
    )
    pages = [
        {
            "items": [
                {
                    "id": "a",
                    "name": "One",
                    "category": "electronics",
                    "price": "10.00",
                    "availability": "in_stock",
                    "created_at": "2020-01-01T00:00:00Z",
                    "updated_at": "2020-01-02T00:00:00Z",
                },
                {
                    "id": "b",
                    "name": "Two",
                    "category": "electronics",
                    "price": "11.00",
                    "availability": "in_stock",
                    "created_at": "2020-01-01T00:00:00Z",
                    "updated_at": "2020-01-02T00:00:00Z",
                },
            ],
            "next_page_token": "tok-2",
        },
        {
            "items": [
                {
                    "id": "c",
                    "name": "Three",
                    "category": "electronics",
                    "price": "12.00",
                    "availability": "in_stock",
                    "created_at": "2020-01-01T00:00:00Z",
                    "updated_at": "2020-01-02T00:00:00Z",
                },
            ],
            "next_page_token": None,
        },
    ]
    requests: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/products/search"
        page_size = request.url.params.get("page_size")
        assert page_size == "2"
        token = request.url.params.get("page_token")
        requests.append(token or "")
        idx = 0 if token is None else 1
        return httpx.Response(200, json=pages[idx])

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://supplier.test") as http:
        queue = FakeQueue()
        await fetch_and_enqueue(settings=settings, http=http, queue=queue)

    assert requests == ["", "tok-2"]
    assert len(queue.sent) == 3
    assert all(m.supplier_id == supplier_id for m in queue.sent)
    assert [m.product.id for m in queue.sent] == ["a", "b", "c"]
    out = capsys.readouterr().out
    assert out.count("enqueued msg_id=") == 3
    assert "product_id=a" in out
    assert "product_id=c" in out


@pytest.mark.asyncio
async def test_fetch_and_enqueue_raises_after_three_503s() -> None:
    supplier_id = UUID("c9a0e840-0e29-41d4-a716-446655440001")
    settings = EngineSettings(
        supplier_id=supplier_id,
        supplier_base_url="http://supplier.test",
        page_size=10,
    )
    calls = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(503, json={"detail": "down"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://supplier.test") as http:
        queue = FakeQueue()
        with pytest.raises(SupplierUnavailableExceeded):
            await fetch_and_enqueue(settings=settings, http=http, queue=queue)

    assert calls["n"] == 3
    assert queue.sent == []


@pytest.mark.asyncio
async def test_fetch_and_enqueue_retries_503_then_completes() -> None:
    supplier_id = UUID("c9a0e840-0e29-41d4-a716-446655440001")
    settings = EngineSettings(
        supplier_id=supplier_id,
        supplier_base_url="http://supplier.test",
        page_size=10,
    )
    calls = {"n": 0}
    ok_body = {
        "items": [
            {
                "id": "x",
                "name": "Item",
                "category": "electronics",
                "price": "1.00",
                "availability": "in_stock",
                "created_at": "2020-01-01T00:00:00Z",
                "updated_at": "2020-01-02T00:00:00Z",
            },
        ],
        "next_page_token": None,
    }

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] <= 2:
            return httpx.Response(503)
        return httpx.Response(200, json=ok_body)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://supplier.test") as http:
        queue = FakeQueue()
        await fetch_and_enqueue(settings=settings, http=http, queue=queue)

    assert calls["n"] == 3
    assert len(queue.sent) == 1
    assert queue.sent[0].product.id == "x"