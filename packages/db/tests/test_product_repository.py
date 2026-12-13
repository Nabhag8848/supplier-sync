from datetime import UTC, datetime
from uuid import UUID

from db.repositories.product_repository import (
    UpsertItemResult,
    UpsertManyResult,
    UpsertOutcome,
    _ingest_message_to_row,
    _parse_upsert_result,
)
from supplier.factories import SupplierProductFactory
from supplier.models import SupplierIngestMessage


def test_ingest_message_to_row_maps_supplier_sync_columns() -> None:
    supplier_id = UUID("c9a0e840-0e29-41d4-a716-446655440001")
    product = SupplierProductFactory.build(id="ext-99", name="Keyboard")
    message = SupplierIngestMessage(supplier_id=supplier_id, product=product)

    row = _ingest_message_to_row(message)

    assert row["supplier_id"] == str(supplier_id)
    assert row["source_id"] == "ext-99"
    assert row["name"] == "Keyboard"
    assert row["category"] == product.category.value
    assert row["price"] == float(product.price)
    assert row["availability"] == product.availability.value
    assert row["source_created_at"] == product.created_at.isoformat()
    assert row["source_updated_at"] == product.updated_at.isoformat()


def test_parse_upsert_result_with_item_outcomes() -> None:
    supplier_id = "c9a0e840-0e29-41d4-a716-446655440001"
    ts = datetime(2026, 1, 1, tzinfo=UTC)
    parsed = _parse_upsert_result(
        {
            "summary": {
                "attempted": 2,
                "inserted": 1,
                "updated": 0,
                "skipped_stale": 1,
                "skipped_identical": 0,
            },
            "items": [
                {
                    "supplier_id": supplier_id,
                    "source_id": "a",
                    "outcome": "inserted",
                    "product_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                },
                {
                    "supplier_id": supplier_id,
                    "source_id": "b",
                    "outcome": "skipped_stale",
                    "skip_reason": "incoming_source_updated_at_older_than_existing",
                    "incoming_source_updated_at": ts.isoformat(),
                    "existing_source_updated_at": "2026-06-01T00:00:00+00:00",
                },
            ],
        },
        attempted=2,
    )
    assert parsed.attempted == 2
    assert parsed.inserted == 1
    assert parsed.skipped_stale == 1
    assert parsed.touched == 1
    assert parsed.skipped == 1
    assert len(parsed.items) == 2
    assert parsed.items[1] == UpsertItemResult(
        supplier_id=UUID(supplier_id),
        source_id="b",
        outcome=UpsertOutcome.SKIPPED_STALE,
        product_id=None,
        incoming_source_updated_at=ts,
        existing_source_updated_at=datetime.fromisoformat("2026-06-01T00:00:00+00:00"),
        skip_reason="incoming_source_updated_at_older_than_existing",
    )