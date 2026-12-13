from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from supplier.models import SupplierIngestMessage

from supabase import AsyncClient


class UpsertOutcome(StrEnum):
    INSERTED = "inserted"
    UPDATED = "updated"
    SKIPPED_STALE = "skipped_stale"
    SKIPPED_IDENTICAL = "skipped_identical"


@dataclass(frozen=True, slots=True)
class UpsertItemResult:
    supplier_id: UUID
    source_id: str
    outcome: UpsertOutcome
    product_id: UUID | None = None
    incoming_source_updated_at: datetime | None = None
    existing_source_updated_at: datetime | None = None
    skip_reason: str | None = None


@dataclass(frozen=True, slots=True)
class UpsertManyResult:
    attempted: int
    inserted: int
    updated: int
    skipped_stale: int
    skipped_identical: int
    items: tuple[UpsertItemResult, ...]

    @property
    def touched(self) -> int:
        return self.inserted + self.updated

    @property
    def skipped(self) -> int:
        return self.skipped_stale + self.skipped_identical


class ProductRepository:
    """``supplier_sync.products`` access (newer-wins batch upsert)."""

    def __init__(self, client: AsyncClient) -> None:
        self._supplier_sync = client.schema("supplier_sync")

    async def get_by_id(self, product_id: UUID) -> dict[str, Any] | None:
        response = await (
            self._supplier_sync.table("products")
            .select(
                "id, supplier_id, source_id, name, category, price, availability, "
                "created_at, source_created_at, source_updated_at, last_updated_at"
            )
            .eq("id", str(product_id))
            .maybe_single()
            .execute()
        )
        data = response.data
        if not isinstance(data, dict):
            return None
        return data

    async def upsert_many(self, messages: Sequence[SupplierIngestMessage]) -> UpsertManyResult:
        if not messages:
            return UpsertManyResult(
                attempted=0,
                inserted=0,
                updated=0,
                skipped_stale=0,
                skipped_identical=0,
                items=(),
            )
        rows = [_ingest_message_to_row(message) for message in messages]
        response = await self._supplier_sync.rpc(
            "upsert_products_batch",
            {"p_rows": rows},
        ).execute()
        return _parse_upsert_result(response.data, attempted=len(messages))


def _ingest_message_to_row(message: SupplierIngestMessage) -> dict[str, Any]:
    product = message.product
    return {
        "supplier_id": str(message.supplier_id),
        "source_id": product.id,
        "name": product.name,
        "category": product.category.value,
        "price": float(product.price),
        "availability": product.availability.value,
        "source_created_at": product.created_at.isoformat(),
        "source_updated_at": product.updated_at.isoformat(),
    }


def _parse_upsert_result(data: object, *, attempted: int) -> UpsertManyResult:
    if not isinstance(data, dict):
        return UpsertManyResult(
            attempted=attempted,
            inserted=0,
            updated=0,
            skipped_stale=0,
            skipped_identical=attempted,
            items=(),
        )
    summary = data.get("summary")
    if not isinstance(summary, dict):
        summary = {}
    raw_items = data.get("items")
    items_list = raw_items if isinstance(raw_items, list) else []
    items = tuple(_parse_item(row) for row in items_list if isinstance(row, dict))
    return UpsertManyResult(
        attempted=int(summary.get("attempted", attempted)),
        inserted=int(summary.get("inserted", 0)),
        updated=int(summary.get("updated", 0)),
        skipped_stale=int(summary.get("skipped_stale", 0)),
        skipped_identical=int(summary.get("skipped_identical", 0)),
        items=items,
    )


def _parse_item(row: dict[str, Any]) -> UpsertItemResult:
    outcome = UpsertOutcome(str(row.get("outcome", UpsertOutcome.SKIPPED_STALE)))
    product_id_raw = row.get("product_id")
    return UpsertItemResult(
        supplier_id=UUID(str(row["supplier_id"])),
        source_id=str(row["source_id"]),
        outcome=outcome,
        product_id=UUID(str(product_id_raw)) if product_id_raw else None,
        incoming_source_updated_at=_parse_optional_datetime(row.get("incoming_source_updated_at")),
        existing_source_updated_at=_parse_optional_datetime(row.get("existing_source_updated_at")),
        skip_reason=_optional_str(row.get("skip_reason")),
    )


def _parse_optional_datetime(value: object) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).replace("Z", "+00:00")
    return datetime.fromisoformat(text)


def _optional_str(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


__all__ = [
    "ProductRepository",
    "UpsertItemResult",
    "UpsertManyResult",
    "UpsertOutcome",
    "_ingest_message_to_row",
]