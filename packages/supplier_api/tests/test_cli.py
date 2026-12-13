from unittest.mock import patch

import pytest

from supplier_api.cli import dev


def test_dev_uses_supplier_api_port(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPPLIER_API_PORT", "9100")
    with patch("supplier_api.cli.subprocess.call", return_value=0) as mocked:
        with pytest.raises(SystemExit) as exc_info:
            dev()
        assert exc_info.value.code == 0
        cmd = mocked.call_args.args[0]
        assert cmd[-2:] == ["--entrypoint", "supplier_api.main:app"]
        assert cmd[cmd.index("--port") + 1] == "9100"