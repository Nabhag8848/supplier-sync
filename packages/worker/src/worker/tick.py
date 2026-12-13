from __future__ import annotations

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


async def poll_once(
    *,
    settings: WorkerSettings,
    queue: PgmqQueue,
) -> int:
    """Read up to ``batch_size`` messages, print each, archive. Returns count handled."""
    messages = await queue.read(batch_size=settings.batch_size)
    for message in messages:
        log_received(message)
        await queue.archive(message.message_id)
    return len(messages)


__all__ = ["log_received", "poll_once"]