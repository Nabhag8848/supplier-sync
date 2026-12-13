# db

Supabase helpers for API / workers (not wired into `packages/api` yet).

| Function                                  | Key                        | RLS                               |
| ----------------------------------------- | -------------------------- | --------------------------------- |
| `create_supabase_rls_async_client`        | `SUPABASE_PUBLISHABLE_KEY` | **Enforced** (anon/authenticated) |
| `create_supabase_bypass_rls_async_client` | `SUPABASE_SECRET_KEY`      | **Bypassed** (service_role)       |

`DbSettings()` loads from repo-root `.env` (see `.env.example`). Legacy env names `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` are still accepted.

Schema SQL: `supabase/migrations/`.

```bash
uv run --package db pytest packages/db/tests
```
