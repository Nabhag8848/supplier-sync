from pydantic_settings import BaseSettings, SettingsConfigDict


class DbSettings(BaseSettings):
    """Reads SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY from the environment."""

    model_config = SettingsConfigDict(
        env_file=(".env",),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    supabase_url: str
    supabase_service_role_key: str