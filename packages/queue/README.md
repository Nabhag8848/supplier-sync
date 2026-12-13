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
msg_id = await queue.send_ingest(message)

for msg in await queue.read(batch_size=5):
    msg.payload.supplier_id
    msg.payload.product.id  # SupplierProduct
    await queue.archive(msg.message_id)
```

`parse_payload` re-exported for workers/tests. Message schema lives in `supplier.SupplierIngestMessage`.

Migration `20261213153000_supabase_queues_supplier_ingest.sql`; expose `pgmq_public` in `supabase/config.toml`.
