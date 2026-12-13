from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from db.client import create_supabase_bypass_rls_async_client
from db.settings import DbSettings
from supabase import AsyncClient

from supplier_queue.messages import QueuePayload, parse_payload
from supplier_queue.settings import QueueSettings, get_queue_settings


@dataclass(frozen=True, slots=True)
class ReceivedMessage:
    message_id: int
    read_count: int
    payload: QueuePayload


class PgmqQueue:
    """Minimal Supabase PGMQ client (``pgmq_public`` send / read / archive).

    Use from workers and API via ``await PgmqQueue.connect()`` (service_role).
    """

    def __init__(self, client: AsyncClient, settings: QueueSettings | None = None) -> None:
        self._pgmq = client.schema("pgmq_public")
        self._settings = settings or get_queue_settings()

    @classmethod
    async def connect(
        cls,
        db_settings: DbSettings | None = None,
        *,
        queue_settings: QueueSettings | None = None,
    ) -> PgmqQueue:
        client = await create_supabase_bypass_rls_async_client(db_settings or DbSettings())
        return cls(client, queue_settings)

    @property
    def queue_name(self) -> str:
        return self._settings.name

    async def send(self, message: dict[str, Any]) -> int:
        response = await self._pgmq.rpc(
            "send",
            {
                "queue_name": self.queue_name,
                "message": message,
                "sleep_seconds": 0,
            },
        ).execute()
        return _first_bigint(response.data)

    async def send_id(self, record_id: str) -> int:
        return await self.send(QueuePayload(id=record_id).model_dump(mode="json"))

    async def read(
        self,
        *,
        batch_size: int = 1,
        visibility_seconds: int | None = None,
    ) -> list[ReceivedMessage]:
        vt = visibility_seconds if visibility_seconds is not None else self._settings.visibility_seconds
        response = await self._pgmq.rpc(
            "read",
            {
                "queue_name": self.queue_name,
                "sleep_seconds": vt,
                "n": batch_size,
            },
        ).execute()
        rows: list[dict[str, Any]] = response.data or []
        return [_row_to_received(row) for row in rows]

    async def archive(self, message_id: int) -> None:
        await self._pgmq.rpc(
            "archive",
            {"queue_name": self.queue_name, "message_id": message_id},
        ).execute()


def _first_bigint(data: object) -> int:
    if isinstance(data, list):
        if not data:
            msg = "pgmq_public.send returned no message id"
            raise RuntimeError(msg)
        return int(data[0])
    if data is None:
        msg = "pgmq_public.send returned no message id"
        raise RuntimeError(msg)
    return int(data)


def _row_to_received(row: dict[str, Any]) -> ReceivedMessage:
    return ReceivedMessage(
        message_id=int(row["msg_id"]),
        read_count=int(row["read_ct"]),
        payload=parse_payload(row["message"]),
    )


__all__ = ["PgmqQueue", "ReceivedMessage"]