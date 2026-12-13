from uuid import UUID

import pytest
from pydantic import ValidationError
from supplier.factories import SupplierProductFactory
from supplier.models import SupplierIngestMessage

LOGITECH = UUID("c9a0e840-0e29-41d4-a716-446655440001")


def test_ingest_message_round_trip() -> None:
    product = SupplierProductFactory.build()
    msg = SupplierIngestMessage(supplier_id=LOGITECH, product=product)
    restored = SupplierIngestMessage.model_validate(msg.model_dump(mode="json"))
    assert restored.supplier_id == LOGITECH
    assert restored.product == product


def test_from_search_item() -> None:
    product = SupplierProductFactory.build()
    msg = SupplierIngestMessage.from_search_item(supplier_id=LOGITECH, item=product)
    assert msg.product is product


def test_rejects_invalid_nested_product() -> None:
    with pytest.raises(ValidationError):
        SupplierIngestMessage.model_validate(
            {
                "supplier_id": str(LOGITECH),
                "product": {"id": "x", "price": -1},
            },
        )


def test_rejects_missing_supplier_id() -> None:
    with pytest.raises(ValidationError):
        SupplierIngestMessage(product=SupplierProductFactory.build())