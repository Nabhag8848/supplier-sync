import tomllib
from pathlib import Path


def repo_root() -> Path:
    """Uv workspace root — where ``uv.lock`` and ``[tool.uv.workspace]`` live."""
    path = Path(__file__).resolve()
    for parent in path.parents:
        if _is_uv_workspace_root(parent):
            return parent
    return Path.cwd()


def _is_uv_workspace_root(directory: Path) -> bool:
    if not (directory / "uv.lock").is_file():
        return False
    pyproject = directory / "pyproject.toml"
    if not pyproject.is_file():
        return False
    with pyproject.open("rb") as handle:
        data = tomllib.load(handle)
    workspace = data.get("tool", {}).get("uv", {}).get("workspace")
    return isinstance(workspace, dict) and "members" in workspace


__all__ = ["repo_root"]
