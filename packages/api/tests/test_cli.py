from unittest.mock import patch

import pytest

from api.cli import dev


def test_dev_uses_api_port_and_entrypoint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_PORT", "9000")
    with patch("api.cli.subprocess.call", return_value=0) as mocked:
        with pytest.raises(SystemExit) as exc_info:
            dev()
        assert exc_info.value.code == 0
        cmd = mocked.call_args.args[0]
        assert cmd[-2:] == ["--entrypoint", "api.main:app"]
        assert cmd[cmd.index("--port") + 1] == "9000"


def test_dev_default_port(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("API_PORT", raising=False)
    with patch("api.cli.subprocess.call", return_value=0) as mocked:
        with pytest.raises(SystemExit):
            dev()
        cmd = mocked.call_args.args[0]
        assert cmd[cmd.index("--port") + 1] == "8000"