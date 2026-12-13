from __future__ import annotations

import httpx
import pytest
from engine.supplier_http import (
    SupplierHttpError,
    SupplierSearchFetcher,
    SupplierUnavailableExceeded,
)


@pytest.mark.asyncio
async def test_fetch_page_waits_on_429_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sleeps: list[float] = []
    calls = {"n": 0}

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    monkeypatch.setattr("engine.supplier_http.asyncio.sleep", fake_sleep)

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, headers={"Retry-After": "2"})
        return httpx.Response(200, json={"items": []})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://supplier.test") as http:
        fetcher = SupplierSearchFetcher(http)
        response = await fetcher.fetch_page({"page_size": 5})

    assert response.status_code == 200
    assert sleeps == [2.0]
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_fetch_page_raises_after_repeated_503() -> None:
    calls = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(503)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://supplier.test") as http:
        fetcher = SupplierSearchFetcher(http)
        with pytest.raises(SupplierUnavailableExceeded) as exc_info:
            await fetcher.fetch_page({"page_size": 5})

    assert exc_info.value.attempts == 3
    assert calls["n"] == 3


@pytest.mark.asyncio
async def test_fetch_page_raises_supplier_http_error_on_unexpected_status() -> None:
    transport = httpx.MockTransport(
        lambda _request: httpx.Response(418, json={"detail": "teapot"}),
    )
    async with httpx.AsyncClient(transport=transport, base_url="http://supplier.test") as http:
        fetcher = SupplierSearchFetcher(http)
        with pytest.raises(SupplierHttpError) as exc_info:
            await fetcher.fetch_page({"page_size": 1})

    assert exc_info.value.status_code == 418