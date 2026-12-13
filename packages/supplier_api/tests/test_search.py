from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from supplier.models import SupplierProduct
from supplier_api.infrastructure.catalog import CatalogStore, reset_catalog
from supplier_api.main import app
from supplier_api.mock.transient import reset_transient_tracker

# Fast fixture size; production default is 5000 (see SupplierApiSettings.catalog_size).
PAGINATION_TEST_CATALOG_SIZE = 75


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_search_pagination(client):
    first = client.get("/v1/products/search", params={"page_size": 3})
    assert first.status_code == 200
    body = first.json()
    assert len(body["items"]) == 3
    assert body["next_page_token"] is not None

    second = client.get(
        "/v1/products/search",
        params={"page_size": 3, "page_token": body["next_page_token"]},
    )
    assert second.status_code == 200
    second_body = second.json()
    assert len(second_body["items"]) == 3
    first_ids = {item["id"] for item in body["items"]}
    second_ids = {item["id"] for item in second_body["items"]}
    assert first_ids.isdisjoint(second_ids)

    token = second_body["next_page_token"]
    total = len(body["items"]) + len(second_body["items"])
    while token is not None:
        response = client.get(
            "/v1/products/search",
            params={"page_size": 3, "page_token": token},
        )
        assert response.status_code == 200
        page = response.json()
        total += len(page["items"])
        token = page["next_page_token"]

    assert total == 10
    assert page["next_page_token"] is None


@pytest.fixture
def seeded_catalog_client() -> Generator[TestClient, None, None]:
    reset_catalog(CatalogStore.seed(PAGINATION_TEST_CATALOG_SIZE))
    reset_transient_tracker(budget=2)
    with TestClient(app) as test_client:
        yield test_client
    reset_catalog(None)
    reset_transient_tracker()


def test_new_catalog_each_search_without_page_token():
    reset_catalog(None)
    reset_transient_tracker()
    with TestClient(app) as ephemeral_client:
        first = ephemeral_client.get(
            "/v1/products/search", params={"page_size": 5}
        ).json()
        second = ephemeral_client.get(
            "/v1/products/search", params={"page_size": 5}
        ).json()
    assert len(first["items"]) == 5
    assert len(second["items"]) == 5
    first_ids = {item["id"] for item in first["items"]}
    second_ids = {item["id"] for item in second["items"]}
    assert first_ids.isdisjoint(second_ids)


def test_normal_scenario_default_page_size_returns_token(seeded_catalog_client):
    response = seeded_catalog_client.get(
        "/v1/products/search",
        params={"scenario": "normal"},
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 20
    assert body["next_page_token"] is not None


def test_normal_scenario_walk_all_pages_ends_with_null_token(seeded_catalog_client):
    token: str | None = None
    total_items = 0
    last_body: dict | None = None

    while True:
        params: dict[str, str | int] = {"page_size": 20}
        if token is not None:
            params["page_token"] = token
        response = seeded_catalog_client.get("/v1/products/search", params=params)
        assert response.status_code == 200
        last_body = response.json()
        total_items += len(last_body["items"])
        token = last_body["next_page_token"]
        if token is None:
            break

    assert total_items == PAGINATION_TEST_CATALOG_SIZE
    assert last_body is not None
    assert last_body["next_page_token"] is None
    assert len(last_body["items"]) == PAGINATION_TEST_CATALOG_SIZE % 20


def test_single_page_when_page_size_covers_catalog(seeded_catalog_client):
    response = seeded_catalog_client.get(
        "/v1/products/search",
        params={"page_size": 100},
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == PAGINATION_TEST_CATALOG_SIZE
    assert body["next_page_token"] is None


def test_search_updated_since_filters(client):
    all_items = client.get(
        "/v1/products/search", params={"page_size": 100}
    ).json()["items"]
    assert len(all_items) >= 2
    parsed_times = sorted(
        datetime.fromisoformat(item["updated_at"]) for item in all_items
    )
    cutoff = parsed_times[len(parsed_times) // 2]
    response = client.get(
        "/v1/products/search",
        params={"updated_since": cutoff.isoformat(), "page_size": 100},
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert 0 < len(items) < len(all_items)
    for item in items:
        assert datetime.fromisoformat(item["updated_at"]) >= cutoff


def test_invalid_row_included_in_scenario(client):
    response = client.get(
        "/v1/products/search",
        params={"scenario": "invalid_rows", "page_size": 5},
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert items[0]["id"] == "invalid-negative-price"
    assert items[0]["price"] == -1.5
    with pytest.raises(ValidationError):
        SupplierProduct.model_validate(items[0])


def test_transient_503_then_success(client):
    params = {"scenario": "transient_503", "page_size": 5}
    assert client.get("/v1/products/search", params=params).status_code == 503
    assert client.get("/v1/products/search", params=params).status_code == 503
    ok = client.get("/v1/products/search", params=params)
    assert ok.status_code == 200
    assert len(ok.json()["items"]) > 0