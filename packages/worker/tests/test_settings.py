import pytest
from worker.settings import WorkerSettings


def test_worker_settings_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: object) -> None:
    monkeypatch.setattr("worker.settings.repo_root", lambda: tmp_path)
    monkeypatch.delenv("WORKER_BATCH_SIZE", raising=False)
    monkeypatch.delenv("WORKER_POLL_INTERVAL_SECONDS", raising=False)
    settings = WorkerSettings()
    assert settings.batch_size == 10
    assert settings.poll_interval_seconds == 5.0


def test_worker_settings_override(monkeypatch: pytest.MonkeyPatch, tmp_path: object) -> None:
    monkeypatch.setattr("worker.settings.repo_root", lambda: tmp_path)
    monkeypatch.setenv("WORKER_BATCH_SIZE", "3")
    monkeypatch.setenv("WORKER_POLL_INTERVAL_SECONDS", "1.5")
    settings = WorkerSettings()
    assert settings.batch_size == 3
    assert settings.poll_interval_seconds == 1.5