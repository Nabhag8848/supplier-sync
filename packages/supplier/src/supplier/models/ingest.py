from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from supplier.models.products import SupplierProduct


class SupplierIngestMessage(BaseModel):
    """One PGMQ ingest unit: internal supplier id + supplier catalog row.

    Not returned by the external search API. The engine builds this from
    ``ProductSearchResponse.items`` and ``ENGINE_SUPPLIER_ID``. Nested
    ``product`` uses the same contract as the supplier search API; the worker
    reads ``payload.product`` after ``SupplierIngestMessage.model_validate``.
    """

    supplier_id: UUID = Field(
        description="FK to ``supplier_sync.suppliers.id`` (e.g. engine ``ENGINE_SUPPLIER_ID``).",
    )
    product: SupplierProduct

    @classmethod
    def from_search_item(
        cls,
        *,
        supplier_id: UUID,
        item: SupplierProduct,
    ) -> SupplierIngestMessage:
        """Build a queue message from one validated search catalog row."""
        return cls(supplier_id=supplier_id, product=item)


__all__ = ["SupplierIngestMessage"]