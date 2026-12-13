# engine

Fetch supplier search → enqueue `SupplierIngestMessage` on PGMQ. Scheduler and HTTP client are added incrementally.

| Env                  | Default                                            |
| -------------------- | -------------------------------------------------- |
| `ENGINE_SUPPLIER_ID` | Logitech seed UUID (`supabase/seed.sql` `…440001`) |

```python
from engine import EngineSettings, get_engine_settings

settings = get_engine_settings()
settings.supplier_id  # uuid.UUID — FK into supplier_sync.suppliers
```

Enqueue via `supplier.SupplierIngestMessage` + `PgmqQueue.send_ingest`. DB upserts, skip reasons, and newer-wins belong in the **worker**.

`EngineSettings` loads repo-root `.env` when present (same pattern as `packages/db` / `packages/queue`).
