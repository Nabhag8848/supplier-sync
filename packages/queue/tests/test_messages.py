import pytest

from supplier_queue.messages import QueuePayload, parse_payload


def test_payload_round_trip() -> None:
    raw = {"id": "ext-42"}
    assert parse_payload(raw).id == "ext-42"


def test_payload_rejects_empty_id() -> None:
    with pytest.raises(Exception):
        QueuePayload(id="")