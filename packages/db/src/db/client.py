from db.settings import DbSettings
from supabase import AsyncClient, create_async_client


async def create_supabase_async_client(settings: DbSettings) -> AsyncClient:
    return await create_async_client(
        settings.supabase_url,
        settings.supabase_service_role_key,
    )