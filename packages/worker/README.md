# worker

Poll PGMQ `supplier_ingest`, read up to `WORKER_BATCH_SIZE` messages per tick, `ProductRepository.upsert_many` (in `packages/db`, newer-wins via `supplier_sync.upsert_products_batch`), `archive_batch` on PGMQ, then print each row.

```bash
uv run --package worker worker-dev
```

| Env                                 | Default     |
| ----------------------------------- | ----------- |
| `WORKER_BATCH_SIZE`                 | `10`        |
| `WORKER_POLL_INTERVAL_SECONDS`      | `5`         |
| `SUPPLIER_QUEUE_NAME`               | (queue pkg) |
| `SUPPLIER_QUEUE_VISIBILITY_SECONDS` | (queue pkg) |

`WorkerSettings` loads repo-root `.env` (same pattern as `packages/engine`).
