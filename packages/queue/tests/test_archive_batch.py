from unittest.mock import AsyncMock, MagicMock

import pytest
from supplier_queue.pgmq import PgmqQueue
from supplier_queue.settings import QueueSettings


@pytest.mark.asyncio
async def test_archive_batch_empty_skips_rpc() -> None:
    rpc = MagicMock()
    rpc.execute = AsyncMock()
    schema = MagicMock()
    schema.rpc.return_value = rpc
    client = MagicMock()
    client.schema.return_value = schema

    queue = PgmqQueue(client, QueueSettings(name="supplier_ingest"))
    assert await queue.archive_batch([]) == []
    schema.rpc.assert_not_called()


@pytest.mark.asyncio
async def test_archive_batch_returns_ids() -> None:
    rpc = MagicMock()
    rpc.execute = AsyncMock(return_value=MagicMock(data=[1, 2]))
    schema = MagicMock()
    schema.rpc.return_value = rpc
    client = MagicMock()
    client.schema.return_value = schema

    queue = PgmqQueue(client, QueueSettings(name="supplier_ingest"))
    archived = await queue.archive_batch([1, 2])
    assert archived == [1, 2]
    schema.rpc.assert_called_once_with(
        "archive_batch",
        {"queue_name": "supplier_ingest", "message_ids": [1, 2]},
    )