from uuid import UUID

import pytest
from db.settings import DbSettings
from supplier.factories import SupplierProductFactory
from supplier.models import SupplierIngestMessage

from supplier_queue import PgmqQueue

LOGITECH = UUID("c9a0e840-0e29-41d4-a716-446655440001")


@pytest.mark.asyncio
async def test_pgmq_queue_delivers_at_least_once() -> None:
    try:
        DbSettings()
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"Supabase .env not configured: {exc}")

    queue = await PgmqQueue.connect()
    message = SupplierIngestMessage(
        supplier_id=LOGITECH,
        product=SupplierProductFactory.build(id="ext-queue-test-1"),
    )
    msg_id = await queue.send_ingest(message)
    assert msg_id > 0

    batch = await queue.read(batch_size=1)
    assert len(batch) == 1
    assert batch[0].payload.supplier_id == LOGITECH
    assert batch[0].payload.product.id == "ext-queue-test-1"

    await queue.archive(batch[0].message_id)