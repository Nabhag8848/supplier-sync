# supplier

Shared **external supplier** contract for supplier-sync:

- Pydantic models and enums aligned with `supplier_sync.products` in Postgres (`supabase/migrations/`).
- Polyfactory + Faker factories for tests and mock catalog seeding.

## Layout

```
src/supplier/
  __init__.py          # Public API (models, enums, SupplierProductFactory)
  enums.py             # ProductCategory, ProductAvailability
  models/
    products.py        # SupplierProduct, ProductSearchResponse
    ingest.py          # SupplierIngestMessage (PGMQ enqueue unit)
  factories/
    _faker.py          # Shared Faker instance + fixed seed
    products.py        # SupplierProductFactory
  catalog.py           # build_product_catalog(size) for mock API / tests
  seed_ids.py          # Stable dev UUIDs (aligned with supabase/seed.sql)
```

Import from the package root or submodules:

```python
from supplier import SupplierProduct, SupplierProductFactory
from supplier.models import ProductSearchResponse, SupplierIngestMessage
from supplier.factories import SupplierProductFactory
```

**Field mapping (supplier JSON → DB):**

| Supplier API field | DB column (via import engine)                           |
| ------------------ | ------------------------------------------------------- |
| `id`               | `source_id`                                             |
| `category`         | `product_category` enum                                 |
| `availability`     | `product_availability` enum                             |
| `created_at`       | `source_created_at`                                     |
| `updated_at`       | `source_updated_at` (row `last_updated_at` set on sync) |

```bash
uv run --package supplier pytest packages/supplier/tests
```
