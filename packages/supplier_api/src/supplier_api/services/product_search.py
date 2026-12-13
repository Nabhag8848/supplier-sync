from datetime import datetime
from typing import Any

from fastapi import HTTPException

from supplier_api.config.settings import SupplierApiSettings
from supplier_api.infrastructure.catalog import resolve_catalog_for_search
from supplier_api.mock.scenarios import Scenario, parse_scenario
from supplier_api.mock.transient import TransientFailureTracker


def search_products(
    *,
    settings: SupplierApiSettings,
    transient: TransientFailureTracker,
    updated_since: datetime | None,
    page_size: int,
    page_token: str | None,
    scenario: str | None,
) -> dict[str, Any]:
    """Run catalog search with mock scenario and transient-failure behavior."""
    active = parse_scenario(scenario, settings.default_scenario)

    if transient.should_fail(active):
        if active is Scenario.TRANSIENT_429:
            raise HTTPException(
                status_code=429,
                detail="rate limit exceeded (mock)",
                headers={"Retry-After": "1"},
            )
        raise HTTPException(status_code=503, detail="temporary unavailable (mock)")

    catalog, catalog_id, offset = resolve_catalog_for_search(
        page_token=page_token,
        catalog_size=settings.catalog_size,
    )
    if not catalog_id:
        return {"items": [], "next_page_token": None}

    items, next_page_token = catalog.search(
        catalog_id=catalog_id,
        offset=offset,
        updated_since=updated_since,
        page_size=page_size,
        scenario=active,
    )
    return {"items": items, "next_page_token": next_page_token}