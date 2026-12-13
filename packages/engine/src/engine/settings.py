from uuid import UUID

from db._paths import repo_root
from pydantic import Field
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from pydantic_settings.sources import DotEnvSettingsSource
from supplier.seed_ids import LOGITECH_SUPPLIER_ID

__all__ = ["LOGITECH_SUPPLIER_ID", "EngineSettings", "get_engine_settings"]


class EngineSettings(BaseSettings):
    """From uv workspace-root ``.env`` (prefix ``ENGINE_``)."""

    model_config = SettingsConfigDict(
        env_prefix="ENGINE_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    supplier_id: UUID = Field(default=LOGITECH_SUPPLIER_ID)
    supplier_base_url: str = Field(
        default="http://127.0.0.1:8001",
        validation_alias="SUPPLIER_BASE_URL",
    )
    import_interval_seconds: int = Field(default=300, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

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