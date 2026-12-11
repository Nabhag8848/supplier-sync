import pytest
from db.settings import DbSettings
from pydantic import ValidationError


def test_db_settings_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:54321")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test-service-role-key")
    settings = DbSettings()
    assert settings.supabase_url == "http://127.0.0.1:54321"
    assert settings.supabase_service_role_key == "test-service-role-key"


def test_db_settings_requires_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    with pytest.raises(ValidationError):
        DbSettings()