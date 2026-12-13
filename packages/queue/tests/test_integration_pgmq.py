import pytest
from db.settings import DbSettings

from supplier_queue import PgmqQueue


@pytest.mark.asyncio
async def test_pgmq_queue_delivers_at_least_once() -> None:
    try:
        DbSettings()
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"Supabase .env not configured: {exc}")

    queue = await PgmqQueue.connect()
    msg_id = await queue.send_id("ext-queue-test-1")
    assert msg_id > 0

    batch = await queue.read(batch_size=1)
    assert len(batch) == 1
    assert batch[0].payload.id == "ext-queue-test-1"

    await queue.archive(batch[0].message_id)