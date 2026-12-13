# queue

Shared [Supabase Queues](https://supabase.com/docs/guides/queues) client for **engine** (enqueue) and **workers** (dequeue). Import `supplier_queue` (not stdlib `queue`).

| Env                                 | Default           |
| ----------------------------------- | ----------------- |
| `SUPPLIER_QUEUE_NAME`               | `supplier_ingest` |
| `SUPPLIER_QUEUE_VISIBILITY_SECONDS` | `30`              |

```python
from supplier.models import SupplierIngestMessage
from supplier_queue import PgmqQueue, parse_payload

queue = await PgmqQueue.connect()  # service_role via packages/db

message = SupplierIngestMessage.from_search_item(
    supplier_id=settings.supplier_id,
    item=supplier_product_row,
)
msg_ids = await queue.send_ingest_batch([message, other_message])
msg_id = await queue.send_ingest(message)  # single-message helper

for msg in await queue.read(batch_size=5):
    msg.payload.supplier_id
    msg.payload.product.id  # SupplierProduct
    await queue.archive(msg.message_id)
    await queue.archive_batch([msg.message_id, other_id])
    # Worker path: merge upsert outcome into message body, then archive
    await queue.archive_ingest_batch(
        [{"message_id": msg.message_id, "outcome": "skipped_stale", "skip_reason": "..."}]
    )
```

Archived rows include optional `ingest_processing` on the message JSON (see `supplier.IngestProcessingRecord`).

```

`parse_payload` re-exported for workers/tests. Message schema lives in `supplier.SupplierIngestMessage`.

Migration `20261213153000_supabase_queues_supplier_ingest.sql`; expose `pgmq_public` in `supabase/config.toml`.
```
