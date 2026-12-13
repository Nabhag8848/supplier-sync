# worker

Poll PGMQ `supplier_ingest`, read up to `WORKER_BATCH_SIZE` messages per tick, print payload summary, archive. v0: no DB upsert or validation.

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
