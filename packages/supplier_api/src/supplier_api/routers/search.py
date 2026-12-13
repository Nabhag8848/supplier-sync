from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from supplier_api.config.settings import SupplierApiSettings, get_settings
from supplier_api.mock.transient import TransientFailureTracker, get_transient_tracker
from supplier_api.services.product_search import search_products

router = APIRouter(tags=["products"])


@router.get("/v1/products/search")
def search_products_route(
    settings: Annotated[SupplierApiSettings, Depends(get_settings)],
    transient: Annotated[TransientFailureTracker, Depends(get_transient_tracker)],
    updated_since: datetime | None = None,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    page_token: str | None = None,
    scenario: str | None = None,
) -> dict[str, Any]:
    """Search catalog; ``updated_since`` filters on each item's ``updated_at``.

    Each request without ``page_token`` builds a new catalog via
    ``supplier.build_product_catalog`` (``SUPPLIER_API_CATALOG_SIZE``). Later pages
    must pass ``page_token`` from the previous response for the same session.

    ``next_page_token`` is non-null only when more items remain after this page.
    """
    return search_products(
        settings=settings,
        transient=transient,
        updated_since=updated_since,
        page_size=page_size,
        page_token=page_token,
        scenario=scenario,
    )