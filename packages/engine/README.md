# engine

Fetch supplier search (paginated) → map each page to `SupplierIngestMessage` rows → PGMQ `send_ingest_batch` (one RPC per page). Supplier HTTP retries live in `supplier_http` (`SupplierSearchFetcher`, `SupplierError` types).

```bash
# supplier_api on :8001, Supabase up, .env filled (SUPABASE_SECRET_KEY for PGMQ)
uv run --package engine engine-dev
```

| Env                              | Default                                            |
| -------------------------------- | -------------------------------------------------- |
| `ENGINE_SUPPLIER_ID`             | Logitech seed UUID (`supabase/seed.sql` `…440001`) |
| `SUPPLIER_BASE_URL`              | `http://127.0.0.1:8001`                            |
| `ENGINE_IMPORT_INTERVAL_SECONDS` | `300`                                              |
| `ENGINE_PAGE_SIZE`               | `20` (max 100 per supplier API)                    |

Uses `AsyncIOScheduler`: one immediate fetch on startup, then repeat on the interval (`max_instances=1`). DB upserts, validation, and skip reasons belong in the **worker**.

`EngineSettings` loads repo-root `.env` when present (same pattern as `packages/db` / `packages/queue`).
