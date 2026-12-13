from db._paths import repo_root
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from pydantic_settings.sources import DotEnvSettingsSource


class SupplierApiSettings(BaseSettings):
    """Reads ``SUPPLIER_API_*`` from uv workspace-root ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="SUPPLIER_API_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    catalog_size: int = 5000
    default_scenario: str = "normal"
    transient_failure_budget: int = 2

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


def get_settings() -> SupplierApiSettings:
    return SupplierApiSettings()