from db._paths import repo_root


def test_repo_root_is_uv_workspace() -> None:
    root = repo_root()
    assert (root / "uv.lock").is_file()
    assert (root / "pyproject.toml").is_file()
    assert (root / ".env.example").is_file()