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
supabase db reset                    # migrations + seed.sql
```

Deploy to cloud: `supabase login` → `supabase link` → `supabase db push --remote`

| Path                   | Purpose                                                  |
| ---------------------- | -------------------------------------------------------- |
| `supabase/migrations/` | Versioned schema changes                                 |
| `supabase/seed.sql`    | Local dev seed data                                      |
| `packages/db`          | Supabase helpers (wire into api when you need DB routes) |

## API (`packages/api`)

```bash
uv run --package api fastapi dev
uv run --package api pytest packages/api/tests
uv run --package db pytest packages/db/tests
```

`GET /health` and `/docs` — minimal app for now.
