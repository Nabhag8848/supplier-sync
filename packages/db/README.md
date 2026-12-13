# db

Supabase helpers for API / workers (not wired into `packages/api` yet).

| Function                                  | Key                        | RLS                               |
| ----------------------------------------- | -------------------------- | --------------------------------- |
| `create_supabase_rls_async_client`        | `SUPABASE_PUBLISHABLE_KEY` | **Enforced** (anon/authenticated) |
| `create_supabase_bypass_rls_async_client` | `SUPABASE_SECRET_KEY`      | **Bypassed** (service_role)       |

`DbSettings()` loads repo-root `.env` (uv workspace root: `uv.lock` + `[tool.uv.workspace]` in root `pyproject.toml`; see `.env.example`). Legacy env names `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` are still accepted.

Schema SQL: `supabase/migrations/`.

**Repositories:** `ProductRepository.upsert_many` returns `UpsertManyResult` with per-row `UpsertItemResult` (`outcome`, `skip_reason`, timestamps) from `supplier_sync.upsert_products_batch` (newer-wins on `source_updated_at`).

```bash
uv run --package db pytest packages/db/tests
```
