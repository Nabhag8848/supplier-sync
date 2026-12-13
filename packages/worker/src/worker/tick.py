from __future__ import annotations

from typing import Any

from db.repositories import ProductRepository, UpsertItemResult, UpsertOutcome
from supplier_queue import PgmqQueue, ReceivedMessage

from worker.settings import WorkerSettings


def log_received(message: ReceivedMessage) -> None:
    payload = message.payload
    product = payload.product
    line = (
        f"msg_id={message.message_id} read_count={message.read_count} "
        f"supplier_id={payload.supplier_id} product_id={product.id} "
        f"name={product.name!r}"
    )
    print(line, flush=True)


def log_skip(item: UpsertItemResult) -> None:
    line = (
        f"skipped supplier_id={item.supplier_id} product_id={item.source_id} "
        f"outcome={item.outcome} reason={item.skip_reason!r} "
        f"incoming_source_updated_at={item.incoming_source_updated_at} "
        f"existing_source_updated_at={item.existing_source_updated_at}"
    )
    print(line, flush=True)


def build_ingest_archive_records(
    messages: list[ReceivedMessage],
    items: tuple[UpsertItemResult, ...],
) -> list[dict[str, Any]]:
    outcomes = {(item.supplier_id, item.source_id): item for item in items}
    records: list[dict[str, Any]] = []
    for message in messages:
        payload = message.payload
        item = outcomes.get((payload.supplier_id, payload.product.id))
        record: dict[str, Any] = {
            "message_id": message.message_id,
            "outcome": item.outcome.value if item else "unknown",
        }
        if item is None:
            records.append(record)
            continue
        if item.skip_reason is not None:
            record["skip_reason"] = item.skip_reason
        if item.product_id is not None:
            record["product_id"] = str(item.product_id)
        if item.incoming_source_updated_at is not None:
            record["incoming_source_updated_at"] = item.incoming_source_updated_at.isoformat()
        if item.existing_source_updated_at is not None:
            record["existing_source_updated_at"] = item.existing_source_updated_at.isoformat()
        records.append(record)
    return records


async def poll_once(
    *,
    settings: WorkerSettings,
    queue: PgmqQueue,
    product_repo: ProductRepository,
) -> int:
    """Read a batch, upsert products, enrich + archive message ids, log rows."""
    messages = await queue.read(batch_size=settings.batch_size)
    if not messages:
        return 0

    upsert_result = await product_repo.upsert_many([message.payload for message in messages])
    for item in upsert_result.items:
        if item.outcome in (UpsertOutcome.SKIPPED_STALE, UpsertOutcome.SKIPPED_IDENTICAL):
            log_skip(item)

    archive_records = build_ingest_archive_records(messages, upsert_result.items)
    await queue.archive_ingest_batch(archive_records)
    for message in messages:
        log_received(message)
    return len(messages)


__all__ = ["build_ingest_archive_records", "log_received", "log_skip", "poll_once"]