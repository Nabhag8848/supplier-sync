# db

Supabase helpers for api / workers (not wired into the API yet).

- `DbSettings()` — loads `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` (see repo `.env.example`)
- `create_supabase_async_client(settings)` — call when a route or job needs the DB

Schema SQL: `supabase/migrations/` at the repo root.

```bash
uv run --package db pytest packages/db/tests
```
