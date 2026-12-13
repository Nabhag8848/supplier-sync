from __future__ import annotations

import base64
import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from supplier.catalog import build_product_catalog
from supplier.factories import SupplierProductFactory
from supplier.models import SupplierProduct

from supplier_api.mock.scenarios import Scenario

INVALID_SAMPLE: dict[str, Any] = {
    "id": "invalid-negative-price",
    "name": "Bad price row",
    "category": "electronics",
    "price": -1.5,
    "availability": "in_stock",
    "created_at": datetime(2026, 5, 1, 12, 0, 0, tzinfo=UTC).isoformat(),
    "updated_at": datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC).isoformat(),
}


def encode_page_token(catalog_id: str, offset: int) -> str:
    payload = json.dumps(
        {"catalog_id": catalog_id, "offset": offset},
        separators=(",", ":"),
    )
    return base64.urlsafe_b64encode(payload.encode("ascii")).decode("ascii")


def decode_page_token(token: str | None) -> tuple[str | None, int]:
    if not token:
        return None, 0
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii"))
        data = json.loads(raw)
        if "catalog_id" in data:
            return str(data["catalog_id"]), max(0, int(data["offset"]))
        # Legacy tokens (offset only) — treat as unknown session.
        return None, 0
    except (ValueError, KeyError, json.JSONDecodeError, TypeError):
        return None, 0


@dataclass
class CatalogStore:
    """In-memory product catalog for one mock supplier search session."""

    items: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_products(cls, products: list[SupplierProduct]) -> CatalogStore:
        return cls(items=[_product_to_json(p) for p in products])

    @classmethod
    def seed(cls, size: int) -> CatalogStore:
        return cls.from_products(build_product_catalog(size))

    def search(
        self,
        *,
        catalog_id: str,
        offset: int,
        updated_since: datetime | None,
        page_size: int,
        scenario: Scenario,
    ) -> tuple[list[dict[str, Any]], str | None]:
        if scenario is Scenario.EMPTY:
            return [], None

        working = list(self.items)
        if scenario is Scenario.MULTI_PAGE and len(working) < 30:
            extra = SupplierProductFactory.batch(30 - len(working))
            working.extend(_product_to_json(p) for p in extra)

        if updated_since is not None:
            working = [
                row
                for row in working
                if _parse_updated_at(row) >= updated_since
            ]

        working.sort(key=_parse_updated_at)

        page = working[offset : offset + page_size]
        if not page:
            return [], None

        next_offset = offset + len(page)
        next_token = (
            encode_page_token(catalog_id, next_offset)
            if next_offset < len(working)
            else None
        )

        if scenario is Scenario.INVALID_ROWS and offset == 0:
            page = [INVALID_SAMPLE, *page]

        return page, next_token


_sessions: dict[str, CatalogStore] = {}
_pinned_catalog: CatalogStore | None = None


def resolve_catalog_for_search(
    *,
    page_token: str | None,
    catalog_size: int,
) -> tuple[CatalogStore, str, int]:
    """Return store, session id, and slice offset for this search request.

    No ``page_token`` starts a **new** session: builds a fresh catalog via
    ``supplier.build_product_catalog`` unless tests pin a catalog with
    ``reset_catalog(store)``.
    """
    catalog_id, offset = decode_page_token(page_token)
    if catalog_id is not None:
        store = _sessions.get(catalog_id)
        if store is not None:
            return store, catalog_id, offset
        return CatalogStore(), "", 0

    global _pinned_catalog
    if _pinned_catalog is not None:
        store = _pinned_catalog
    else:
        store = CatalogStore.seed(catalog_size)

    catalog_id = uuid.uuid4().hex
    _sessions[catalog_id] = store
    return store, catalog_id, 0


def reset_catalog(store: CatalogStore | None = None) -> None:
    """Clear search sessions; optionally pin the next new session's catalog (tests)."""
    global _pinned_catalog, _sessions
    _sessions.clear()
    _pinned_catalog = store


def _product_to_json(product: SupplierProduct) -> dict[str, Any]:
    return product.model_dump(mode="json")


def _parse_updated_at(row: dict[str, Any]) -> datetime:
    raw = row.get("updated_at")
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=UTC)
    if isinstance(raw, str):
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    return datetime.min.replace(tzinfo=UTC)