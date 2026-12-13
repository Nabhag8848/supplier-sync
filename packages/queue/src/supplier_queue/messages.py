from pydantic import BaseModel, Field


class QueuePayload(BaseModel):
    """Minimal ingest reference (e.g. supplier external product id)."""

    id: str = Field(min_length=1)


def parse_payload(raw: object) -> QueuePayload:
    return QueuePayload.model_validate(raw)


__all__ = ["QueuePayload", "parse_payload"]