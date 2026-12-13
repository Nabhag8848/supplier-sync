from supplier import LOGITECH_SUPPLIER_ID
from supplier.seed_ids import LOGITECH_SUPPLIER_ID as LOGITECH_FROM_MODULE


def test_logitech_seed_id_stable() -> None:
    assert LOGITECH_SUPPLIER_ID == LOGITECH_FROM_MODULE
    assert str(LOGITECH_SUPPLIER_ID) == "c9a0e840-0e29-41d4-a716-446655440001"