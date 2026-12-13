from db.settings import DbSettings
from supabase import AsyncClient, create_async_client


async def create_supabase_rls_async_client(settings: DbSettings) -> AsyncClient:
    """Client that respects RLS (publishable / anon key).

    Use for user-facing API paths. Pass a user JWT via ``client.auth`` or
    PostgREST headers so policies run as ``authenticated``.
    """
    return await create_async_client(
        settings.supabase_url,
        settings.supabase_publishable_key,
    )


async def create_supabase_bypass_rls_async_client(settings: DbSettings) -> AsyncClient:
    """Client that bypasses RLS (secret / service_role key).

    Use only for trusted workers and admin jobs — never expose this key to clients.
    """
    return await create_async_client(
        settings.supabase_url,
        settings.supabase_secret_key,
    )