from unittest.mock import AsyncMock, MagicMock

import pytest
from supplier.factories import SupplierProductFactory
from supplier.models import SupplierIngestMessage
from supplier.seed_ids import LOGITECH_SUPPLIER_ID
from supplier_queue.pgmq import PgmqQueue
from supplier_queue.settings import QueueSettings


@pytest.mark.asyncio
async def test_send_ingest_batch_empty_skips_rpc() -> None:
    rpc = MagicMock()
    rpc.execute = AsyncMock()
    schema = MagicMock()
    schema.rpc.return_value = rpc
    client = MagicMock()
    client.schema.return_value = schema

    queue = PgmqQueue(client, QueueSettings(name="supplier_ingest"))
    assert await queue.send_ingest_batch([]) == []
    schema.rpc.assert_not_called()


@pytest.mark.asyncio
async def test_send_ingest_batch_returns_ids() -> None:
    rpc = MagicMock()
    rpc.execute = AsyncMock(return_value=MagicMock(data=[10, 11]))
    schema = MagicMock()
    schema.rpc.return_value = rpc
    client = MagicMock()
    client.schema.return_value = schema

    messages = [
        SupplierIngestMessage(
            supplier_id=LOGITECH_SUPPLIER_ID,
            product=SupplierProductFactory.build(id="a"),
        ),
        SupplierIngestMessage(
            supplier_id=LOGITECH_SUPPLIER_ID,
            product=SupplierProductFactory.build(id="b"),
        ),
    ]
    queue = PgmqQueue(client, QueueSettings(name="supplier_ingest"))
    ids = await queue.send_ingest_batch(messages)
    assert ids == [10, 11]
    call = schema.rpc.call_args
    assert call.args[0] == "send_batch"
    body = call.args[1]
    assert body["queue_name"] == "supplier_ingest"
    assert len(body["messages"]) == 2