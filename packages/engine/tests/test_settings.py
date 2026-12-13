from uuid import UUID

import pytest
from engine.settings import LOGITECH_SUPPLIER_ID, EngineSettings


def test_engine_settings_default_supplier_id(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object,
) -> None:
    monkeypatch.setattr("engine.settings.repo_root", lambda: tmp_path)
    monkeypatch.delenv("ENGINE_SUPPLIER_ID", raising=False)
    settings = EngineSettings()
    assert settings.supplier_id == LOGITECH_SUPPLIER_ID


def test_engine_settings_override_supplier_id(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object,
) -> None:
    samsung = UUID("c9a0e840-0e29-41d4-a716-446655440002")
    monkeypatch.setattr("engine.settings.repo_root", lambda: tmp_path)
    monkeypatch.setenv("ENGINE_SUPPLIER_ID", str(samsung))
    settings = EngineSettings()
    assert settings.supplier_id == samsung