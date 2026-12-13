# supplier-sync

uv workspace for supplier sync services.

## Setup

```bash
uv sync --all-packages --all-groups
```

For Supabase / `packages/db` only: `cp .env.example .env` and fill keys after `supabase start`. The API health check does not need `.env`.

Plain `uv sync` only syncs the root project; use `--all-packages --all-groups` for api/db dev tools.

Dev servers use `[project.scripts]` with **unique** names per workspace member (`api-dev`, `supplier-api-dev`), not `[tool.uv.scripts]` (uv has no task runner). Two packages cannot both install a console script named `dev` into the shared `.venv`.

## Database (Supabase + versioned SQL)

Schema is defined in **`supabase/migrations/`** (PostgreSQL DDL). Apply locally:

```bash
brew install supabase/tap/supabase   # if needed
supabase start
supabase db reset                    # applies migrations/
```

Deploy to cloud: `supabase login` → `supabase link` → `supabase db push --remote`

| Path                    | Purpose                                                     |
| ----------------------- | ----------------------------------------------------------- |
| `supabase/migrations/`  | Versioned schema changes                                    |
| `supabase/seed.sql`     | Dev seed data (suppliers; applied on `supabase db reset`)   |
| `packages/db`           | Supabase helpers (wire into api when you need DB routes)    |
| `packages/supplier`     | Shared supplier contract (models, factories)                |
| `packages/supplier_api` | Mock external supplier API (separate process/port)          |
| `packages/queue`        | PGMQ client (`SupplierIngestMessage` / `send_ingest`)       |
| `packages/engine`       | Fetch/enqueue engine (`uv run --package engine engine-dev`) |
| `packages/worker`       | Ingest worker (`uv run --package worker worker-dev`)        |

## API (`packages/api`)

```bash
uv run --package api api-dev             # port 8000 (API_PORT in .env); or: python -m api
uv run --package api pytest packages/api/tests
uv run --package db pytest packages/db/tests
```

`GET /health` and `/docs` at http://127.0.0.1:8000 when the dev server is running.

## Mock supplier (`packages/supplier_api`)

Separate port **8001** (`SUPPLIER_API_PORT` in `.env.example`):

```bash
uv run --package supplier_api supplier-api-dev   # port 8001 (SUPPLIER_API_PORT); or: python -m supplier_api
# SUPPLIER_BASE_URL=http://127.0.0.1:8001 in .env for packages/api client (when wired)
uv run --package supplier_api pytest packages/supplier_api/tests
```

See `packages/supplier_api/README.md` for `scenario` knobs and env vars.

## Import engine (`packages/engine`)

```bash
uv run --package engine engine-dev
uv run --package engine pytest packages/engine/tests
```

Needs `SUPPLIER_BASE_URL`, `SUPABASE_SECRET_KEY`, and `SUPPLIER_QUEUE_*` in `.env` when enqueueing to local PGMQ.

## Ingest worker (`packages/worker`)

```bash
uv run --package worker worker-dev
uv run --package worker pytest packages/worker/tests
```

Uses `WORKER_BATCH_SIZE` (default 10) and `SUPPLIER_QUEUE_*` / `SUPABASE_SECRET_KEY` from `.env`.

## Cursor agent skills

Project skills live under `.agents/skills/` (Supabase, uv, Terraform, FastAPI/Pydantic, typed Python, docs). Versions are pinned in `skills-lock.json`.

```bash
npx skills install -y -a cursor   # restore after clone
npx skills list                   # inspect what is linked for Cursor
```

Vendor catalogs: [Supabase AI skills](https://supabase.com/docs/guides/getting-started/ai-skills), [astral-sh/agent-plugins](https://github.com/astral-sh/agent-plugins), [hashicorp/agent-skills](https://github.com/hashicorp/agent-skills), [pydantic/skills](https://github.com/pydantic/skills), [fastapi/fastapi](https://github.com/fastapi/fastapi) (`.agents/skills/fastapi`).
