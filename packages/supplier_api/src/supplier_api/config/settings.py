from pydantic_settings import BaseSettings, SettingsConfigDict


class SupplierApiSettings(BaseSettings):
    """Reads ``SUPPLIER_API_*`` from the environment and repo-root ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="SUPPLIER_API_",
        env_file=(".env",),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    catalog_size: int = 5000
    default_scenario: str = "normal"
    transient_failure_budget: int = 2


def get_settings() -> SupplierApiSettings:
    return SupplierApiSettings()