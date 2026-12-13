# queue

Shared [Supabase Queues](https://supabase.com/docs/guides/queues) client for **API** (enqueue) and **workers** (dequeue). Import `supplier_queue` (not stdlib `queue`).

| Env                                 | Default           |
| ----------------------------------- | ----------------- |
| `SUPPLIER_QUEUE_NAME`               | `supplier_ingest` |
| `SUPPLIER_QUEUE_VISIBILITY_SECONDS` | `30`              |

```python
from supplier_queue import PgmqQueue

queue = await PgmqQueue.connect()          # service_role via packages/db

msg_id = await queue.send_id("ext-123")    # payload {"id": "..."}
# or: await queue.send({"id": "ext-123"})

for msg in await queue.read(batch_size=5):
    msg.payload.id
    await queue.archive(msg.message_id)
```

Migration `20261213153000_supabase_queues_supplier_ingest.sql`; expose `pgmq_public` in `supabase/config.toml`.
