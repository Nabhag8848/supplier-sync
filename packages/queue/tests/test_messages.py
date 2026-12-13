from uuid import UUID

import pytest
from pydantic import ValidationError
from supplier.factories import SupplierProductFactory
from supplier.models import SupplierIngestMessage

from supplier_queue.messages import parse_payload

LOGITECH = UUID("c9a0e840-0e29-41d4-a716-446655440001")


def test_parse_payload_round_trip() -> None:
    product = SupplierProductFactory.build()
    raw = {
        "supplier_id": str(LOGITECH),
        "product": product.model_dump(mode="json"),
    }
    parsed = parse_payload(raw)
    assert parsed.supplier_id == LOGITECH
    assert parsed.product == product


def test_parse_payload_rejects_legacy_id_only_shape() -> None:
    with pytest.raises(ValidationError):
        parse_payload({"id": "ext-42"})