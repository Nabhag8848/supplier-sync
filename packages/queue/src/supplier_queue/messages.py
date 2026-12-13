from supplier.models import SupplierIngestMessage


def parse_payload(raw: object) -> SupplierIngestMessage:
    """Validate a PGMQ message body as :class:`~supplier.models.SupplierIngestMessage`."""
    return SupplierIngestMessage.model_validate(raw)


__all__ = ["parse_payload"]