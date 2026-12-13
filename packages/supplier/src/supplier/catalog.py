from supplier.factories import SupplierProductFactory
from supplier.models import SupplierProduct


def build_product_catalog(size: int) -> list[SupplierProduct]:
    """Generate ``size`` mock supplier products (Polyfactory + Faker)."""
    if size < 0:
        msg = "size must be >= 0"
        raise ValueError(msg)
    if size == 0:
        return []
    return SupplierProductFactory.batch(size)