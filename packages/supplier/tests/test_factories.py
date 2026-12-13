from datetime import UTC, datetime

from supplier.factories import SupplierProductFactory


def test_factory_updated_at_not_before_created_at() -> None:
    now = datetime.now(UTC)
    for _ in range(20):
        product = SupplierProductFactory.build()
        assert product.updated_at >= product.created_at
        assert product.updated_at <= now
        assert product.created_at.tzinfo is not None
        assert product.updated_at.tzinfo is not None