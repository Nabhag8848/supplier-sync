from uuid import UUID

from pydantic import Field
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict
from pydantic_settings.sources import DotEnvSettingsSource

from db._paths import repo_root

# Dev default matches supabase/seed.sql (Logitech).
LOGITECH_SUPPLIER_ID = UUID("c9a0e840-0e29-41d4-a716-446655440001")


class EngineSettings(BaseSettings):
    """From uv workspace-root ``.env`` (prefix ``ENGINE_``)."""

    model_config = SettingsConfigDict(
        env_prefix="ENGINE_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    supplier_id: UUID = Field(default=LOGITECH_SUPPLIER_ID)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (
            init_settings,
            env_settings,
            DotEnvSettingsSource(settings_cls, repo_root() / ".env"),
            file_secret_settings,
        )


def get_engine_settings() -> EngineSettings:
    return EngineSettings()


__all__ = ["LOGITECH_SUPPLIER_ID", "EngineSettings", "get_engine_settings"]