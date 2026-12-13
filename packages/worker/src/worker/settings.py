from db._paths import repo_root
from pydantic import Field
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from pydantic_settings.sources import DotEnvSettingsSource

__all__ = ["WorkerSettings", "get_worker_settings"]


class WorkerSettings(BaseSettings):
    """From uv workspace-root ``.env`` (prefix ``WORKER_``)."""

    model_config = SettingsConfigDict(
        env_prefix="WORKER_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    batch_size: int = Field(default=10, ge=1, le=100)
    poll_interval_seconds: float = Field(default=5.0, ge=0.1)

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


def get_worker_settings() -> WorkerSettings:
    return WorkerSettings()