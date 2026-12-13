from unittest.mock import AsyncMock, MagicMock

import pytest
from supplier_queue.pgmq import PgmqQueue
from supplier_queue.settings import QueueSettings


@pytest.mark.asyncio
async def test_archive_ingest_batch_calls_rpc() -> None:
    rpc = MagicMock()
    rpc.execute = AsyncMock(return_value=MagicMock(data=[9]))
    schema = MagicMock()
    schema.rpc.return_value = rpc
    client = MagicMock()
    client.schema.return_value = schema

    queue = PgmqQueue(client, QueueSettings(name="supplier_ingest"))
    records = [
        {
            "message_id": 9,
            "outcome": "skipped_stale",
            "skip_reason": "incoming_source_updated_at_older_than_existing",
        },
    ]
    archived = await queue.archive_ingest_batch(records)
    assert archived == [9]
    schema.rpc.assert_called_once_with(
        "archive_ingest_batch",
        {"queue_name": "supplier_ingest", "records": records},
    )