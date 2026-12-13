from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from supplier.enums import ProductAvailability, ProductCategory


class ProductResponse(BaseModel):
    """Stored product row exposed by the main API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    supplier_id: UUID
    source_id: str = Field(min_length=1, description="External supplier product id")
    name: str = Field(min_length=1)
    category: ProductCategory
    price: Decimal = Field(ge=0, decimal_places=2)
    availability: ProductAvailability
    created_at: datetime
    source_created_at: datetime | None = None
    source_updated_at: datetime | None = None
    last_updated_at: datetime

    @classmethod
    def from_db_row(cls, row: dict[str, Any]) -> ProductResponse:
        return cls.model_validate(row)


__all__ = ["ProductResponse"]