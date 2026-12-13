from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from uuid import UUID

import pytest
from db.repositories import UpsertItemResult, UpsertManyResult, UpsertOutcome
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

    archived_records: list[dict[str, object]] = field(default_factory=list)

    async def archive_ingest_batch(self, records: list[dict[str, object]]) -> list[int]:
        self.archived_records.extend(records)
        ids = [int(record["message_id"]) for record in records]
        self.archived.extend(ids)
        return ids


@dataclass
class FakeProductRepository:
    stored: list[SupplierIngestMessage] = field(default_factory=list)

    async def upsert_many(self, messages: Sequence[SupplierIngestMessage]) -> UpsertManyResult:
        self.stored.extend(messages)
        n = len(messages)
        items = tuple(
            UpsertItemResult(
                supplier_id=message.supplier_id,
                source_id=message.product.id,
                outcome=UpsertOutcome.INSERTED,
            )
            for message in messages
        )
        return UpsertManyResult(
            attempted=n,
            inserted=n,
            updated=0,
            skipped_stale=0,
            skipped_identical=0,
            items=items,
        )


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
    product_repo = FakeProductRepository()

    count = await poll_once(settings=settings, queue=queue, product_repo=product_repo)

    assert count == 1
    assert queue.read_batch_size == 10
    assert queue.archived == [42]
    assert queue.archived_records[0]["message_id"] == 42
    assert queue.archived_records[0]["outcome"] == "inserted"
    assert len(product_repo.stored) == 1
    assert product_repo.stored[0].product.id == "sku-1"
    out = capsys.readouterr().out
    assert "msg_id=42" in out
    assert "product_id=sku-1" in out
    assert "Mouse" in out