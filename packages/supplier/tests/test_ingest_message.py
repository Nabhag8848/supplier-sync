import pytest
from pydantic import ValidationError
from supplier.factories import SupplierProductFactory
from supplier.models import SupplierIngestMessage
from supplier.seed_ids import LOGITECH_SUPPLIER_ID


def test_ingest_message_round_trip() -> None:
    product = SupplierProductFactory.build()
    msg = SupplierIngestMessage(supplier_id=LOGITECH_SUPPLIER_ID, product=product)
    restored = SupplierIngestMessage.model_validate(msg.model_dump(mode="json"))
    assert restored.supplier_id == LOGITECH_SUPPLIER_ID
    assert restored.product == product


def test_from_search_item() -> None:
    product = SupplierProductFactory.build()
    msg = SupplierIngestMessage.from_search_item(supplier_id=LOGITECH_SUPPLIER_ID, item=product)
    assert msg.product is product


def test_rejects_invalid_nested_product() -> None:
    with pytest.raises(ValidationError):
        SupplierIngestMessage.model_validate(
            {
                "supplier_id": str(LOGITECH_SUPPLIER_ID),
                "product": {"id": "x", "price": -1},
            },
        )


def test_rejects_missing_supplier_id() -> None:
    with pytest.raises(ValidationError):
        SupplierIngestMessage(product=SupplierProductFactory.build())