from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID

from api.deps import get_product_repository
from api.main import app
from fastapi.testclient import TestClient
from supplier.enums import ProductAvailability, ProductCategory


def test_get_product_returns_row() -> None:
    product_id = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
    supplier_id = UUID("c9a0e840-0e29-41d4-a716-446655440001")
    now = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    row = {
        "id": str(product_id),
        "supplier_id": str(supplier_id),
        "source_id": "ext-42",
        "name": "Wireless Mouse",
        "category": ProductCategory.ELECTRONICS.value,
        "price": "29.99",
        "availability": ProductAvailability.IN_STOCK.value,
        "created_at": now.isoformat(),
        "source_created_at": now.isoformat(),
        "source_updated_at": now.isoformat(),
        "last_updated_at": now.isoformat(),
    }
    mock_repo = MagicMock()
    mock_repo.get_by_id = AsyncMock(return_value=row)

    app.dependency_overrides[get_product_repository] = lambda: mock_repo
    try:
        response = TestClient(app).get(f"/product/{product_id}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(product_id)
    assert body["supplier_id"] == str(supplier_id)
    assert body["source_id"] == "ext-42"
    assert body["name"] == "Wireless Mouse"
    assert body["category"] == ProductCategory.ELECTRONICS.value
    assert Decimal(body["price"]) == Decimal("29.99")
    mock_repo.get_by_id.assert_awaited_once_with(product_id)


def test_get_product_not_found() -> None:
    product_id = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
    mock_repo = MagicMock()
    mock_repo.get_by_id = AsyncMock(return_value=None)

    app.dependency_overrides[get_product_repository] = lambda: mock_repo
    try:
        response = TestClient(app).get(f"/product/{product_id}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


def test_get_product_rejects_invalid_uuid() -> None:
    with TestClient(app) as client:
        response = client.get("/product/not-a-uuid")
    assert response.status_code == 422