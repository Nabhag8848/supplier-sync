from db._paths import repo_root
from pydantic import Field
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from pydantic_settings.sources import DotEnvSettingsSource


class QueueSettings(BaseSettings):
    """From uv workspace-root ``.env`` (prefix ``SUPPLIER_QUEUE_``)."""

    model_config = SettingsConfigDict(
        env_prefix="SUPPLIER_QUEUE_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    name: str = "supplier_ingest"
    visibility_seconds: int = Field(default=30, ge=1)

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


def get_queue_settings() -> QueueSettings:
    return QueueSettings()


__all__ = ["QueueSettings", "get_queue_settings"]