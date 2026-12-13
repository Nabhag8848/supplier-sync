import asyncio
from unittest.mock import AsyncMock, patch

from db.client import (
    create_supabase_bypass_rls_async_client,
    create_supabase_rls_async_client,
)
from db.settings import DbSettings


def _settings() -> DbSettings:
    return DbSettings(
        supabase_url="http://127.0.0.1:54321",
        supabase_publishable_key="publishable-key",
        supabase_secret_key="secret-key",
    )


def test_create_supabase_rls_async_client_uses_publishable_key() -> None:
    settings = _settings()

    async def run() -> None:
        with patch("db.client.create_async_client", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = object()
            await create_supabase_rls_async_client(settings)
            mock_create.assert_awaited_once_with(
                "http://127.0.0.1:54321",
                "publishable-key",
            )

    asyncio.run(run())


def test_create_supabase_bypass_rls_async_client_uses_secret_key() -> None:
    settings = _settings()

    async def run() -> None:
        with patch("db.client.create_async_client", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = object()
            await create_supabase_bypass_rls_async_client(settings)
            mock_create.assert_awaited_once_with(
                "http://127.0.0.1:54321",
                "secret-key",
            )

    asyncio.run(run())