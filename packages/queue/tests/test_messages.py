import pytest
from pydantic import ValidationError
from supplier.factories import SupplierProductFactory
from supplier.seed_ids import LOGITECH_SUPPLIER_ID
from supplier_queue.messages import parse_payload


def test_parse_payload_round_trip() -> None:
    product = SupplierProductFactory.build()
    raw = {
        "supplier_id": str(LOGITECH_SUPPLIER_ID),
        "product": product.model_dump(mode="json"),
    }
    parsed = parse_payload(raw)
    assert parsed.supplier_id == LOGITECH_SUPPLIER_ID
    assert parsed.product == product


def test_parse_payload_rejects_legacy_id_only_shape() -> None:
    with pytest.raises(ValidationError):
        parse_payload({"id": "ext-42"})