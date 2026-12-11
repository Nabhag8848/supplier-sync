import asyncio
from unittest.mock import AsyncMock, patch

from db.client import create_supabase_async_client
from db.settings import DbSettings


def test_create_supabase_async_client_uses_settings() -> None:
    settings = DbSettings(
        supabase_url="http://127.0.0.1:54321",
        supabase_service_role_key="test-key",
    )

    async def run() -> None:
        with patch("db.client.create_async_client", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = object()
            await create_supabase_async_client(settings)
            mock_create.assert_awaited_once_with(
                "http://127.0.0.1:54321",
                "test-key",
            )

    asyncio.run(run())