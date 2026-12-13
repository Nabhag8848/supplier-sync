# supplier-sync

uv workspace for supplier sync services.

## Setup

```bash
uv sync --all-packages --all-groups
```

For Supabase / `packages/db` only: `cp .env.example .env` and fill keys after `supabase start`. The API health check does not need `.env`.

Plain `uv sync` only syncs the root project; use `--all-packages --all-groups` for api/db dev tools.

## Database (Supabase + versioned SQL)

Schema is defined in **`supabase/migrations/`** (PostgreSQL DDL). Apply locally:

```bash
brew install supabase/tap/supabase   # if needed
supabase start
supabase db reset                    # applies migrations/
```

Deploy to cloud: `supabase login` → `supabase link` → `supabase db push --remote`

| Path                    | Purpose                                                   |
| ----------------------- | --------------------------------------------------------- |
| `supabase/migrations/`  | Versioned schema changes                                  |
| `supabase/seed.sql`     | Dev seed data (suppliers; applied on `supabase db reset`) |
| `packages/db`           | Supabase helpers (wire into api when you need DB routes)  |
| `packages/supplier`     | Shared supplier contract (models, factories)              |
| `packages/supplier_api` | Mock external supplier API (separate process/port)        |

## API (`packages/api`)

```bash
uv run --package api dev                 # port 8000 (see API_PORT in .env.example)
uv run --package api pytest packages/api/tests
uv run --package db pytest packages/db/tests
```

`GET /health` and `/docs` at http://127.0.0.1:8000 when the dev server is running.

## Mock supplier (`packages/supplier_api`)

Separate port **8001** (`SUPPLIER_API_PORT` in `.env.example`):

```bash
uv run --package supplier_api dev        # port 8001
# SUPPLIER_BASE_URL=http://127.0.0.1:8001 in .env for packages/api client (when wired)
uv run --package supplier_api pytest packages/supplier_api/tests
```

See `packages/supplier_api/README.md` for `scenario` knobs and env vars.
