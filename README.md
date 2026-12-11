# supplier-sync

uv workspace for supplier sync services.

## Setup

From the repo root, sync **all workspace members** (including `api` dev tools like pytest):

```bash
uv sync --all-packages --all-groups
```

Plain `uv sync` only installs the root project (`supplier-sync`). The root depends on `api` for runtime deps, but for a full dev environment use the command above.

## API (`packages/api`)

```bash
uv run --package api fastapi dev
uv run --package api pytest
uv run --package api ruff check .
```

Health check: `GET http://127.0.0.1:8000/health` — OpenAPI docs: `/docs`.
