from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from supplier.enums import ProductAvailability, ProductCategory


class SupplierProduct(BaseModel):
    """Record as returned by the external supplier API.

    The supplier-facing ``id`` maps to ``source_id`` in ``supplier_sync.products``.
    ``created_at`` / ``updated_at`` are supplier timestamps; the import/sync engine
    maps them onto DB ``source_created_at`` / ``source_updated_at`` (and row
    ``last_updated_at``) — not done in this contract package.
    """

    id: str
    name: str
    category: ProductCategory
    price: Decimal = Field(ge=0)
    availability: ProductAvailability
    created_at: datetime
    updated_at: datetime


class ProductSearchResponse(BaseModel):
    items: list[SupplierProduct]
    next_page_token: str | None = None