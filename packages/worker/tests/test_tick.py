from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

import pytest
from supplier.factories import SupplierProductFactory
from supplier.models import SupplierIngestMessage
from supplier_queue import ReceivedMessage
from worker.settings import WorkerSettings
from worker.tick import poll_once


@dataclass
class FakeQueue:
    read_batch_size: int | None = None
    archived: list[int] = field(default_factory=list)
    _messages: list[ReceivedMessage] = field(default_factory=list)

    async def read(self, *, batch_size: int = 1, visibility_seconds: int | None = None) -> list[ReceivedMessage]:
        self.read_batch_size = batch_size
        return self._messages

    async def archive(self, message_id: int) -> None:
        self.archived.append(message_id)


@pytest.mark.asyncio
async def test_poll_once_reads_batch_prints_and_archives(capsys: pytest.CaptureFixture[str]) -> None:
    supplier_id = UUID("c9a0e840-0e29-41d4-a716-446655440001")
    product = SupplierProductFactory.build(id="sku-1", name="Mouse")
    payload = SupplierIngestMessage(supplier_id=supplier_id, product=product)
    queue = FakeQueue(
        _messages=[
            ReceivedMessage(message_id=42, read_count=1, payload=payload),
        ],
    )
    settings = WorkerSettings(batch_size=10)

    count = await poll_once(settings=settings, queue=queue)

    assert count == 1
    assert queue.read_batch_size == 10
    assert queue.archived == [42]
    out = capsys.readouterr().out
    assert "msg_id=42" in out
    assert "product_id=sku-1" in out
    assert "Mouse" in out