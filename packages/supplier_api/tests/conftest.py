from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from supplier.factories import SupplierProductFactory
from supplier_api.infrastructure.catalog import CatalogStore, reset_catalog
from supplier_api.main import app
from supplier_api.mock.transient import reset_transient_tracker


def _deterministic_catalog() -> CatalogStore:
    rows = []
    for day in range(1, 11):
        ts = datetime(2026, 1, day, 12, 0, 0, tzinfo=UTC)
        product = SupplierProductFactory.build(
            id=f"prod-{day:02d}",
            created_at=ts.replace(hour=8),
            updated_at=ts,
        )
        rows.append(product.model_dump(mode="json"))
    return CatalogStore(items=rows)


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    reset_catalog(_deterministic_catalog())
    reset_transient_tracker(budget=2)
    with TestClient(app) as test_client:
        yield test_client
    reset_catalog(None)
    reset_transient_tracker()