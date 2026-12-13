# supplier-api

Standalone FastAPI app that **mocks an external supplier** (no Supabase, no auth).

## Layout

```
src/supplier_api/
  main.py                 # create_app(); FastAPI entrypoint
  config/settings.py      # SUPPLIER_API_* env settings
  routers/
    health.py             # GET /health
    search.py             # GET /v1/products/search
  services/
    product_search.py     # Scenario + transient failure orchestration
  infrastructure/
    catalog.py            # In-memory catalog, pagination tokens
  mock/
    scenarios.py          # Scenario enum + parsing
    transient.py          # Per-scenario 503/429 budget tracker
```

## Run locally

From the repo root (separate port from the main API):

```bash
cp .env.example .env   # optional: tune SUPPLIER_API_* knobs
uv run --package supplier_api supplier-api-dev   # http://127.0.0.1:8001 (SUPPLIER_API_PORT)
uv run --package supplier_api python -m supplier_api   # same dev server
```

Point the main app at this service (`.env.example` → `SUPPLIER_BASE_URL=http://127.0.0.1:8001`):

### Environment

`SupplierApiSettings` loads repo-root `.env` when present (same pattern as `packages/db`). **Copy `.env.example` to `.env` at the repo root** — that file documents names, defaults, curl examples, and how `SUPPLIER_API_DEFAULT_SCENARIO` interacts with per-request `?scenario=`.

| Variable                                | Default  | Purpose                                                                                                                         |
| --------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `SUPPLIER_API_CATALOG_SIZE`             | `5000`   | Products seeded into in-memory catalog at startup                                                                               |
| `SUPPLIER_API_DEFAULT_SCENARIO`         | `normal` | Default `scenario` when query param omitted (`normal`, `empty`, `invalid_rows`, `transient_503`, `transient_429`, `multi_page`) |
| `SUPPLIER_API_TRANSIENT_FAILURE_BUDGET` | `2`      | Mock 503/429 responses per transient scenario before succeeding                                                                 |

Main app client URL (not `SUPPLIER_API_*`): `SUPPLIER_BASE_URL` — see `.env.example`.

## Endpoints

- `GET /health`
- `GET /v1/products/search` — query: `updated_since` (vs item `updated_at`), `page_size`, `page_token`, `scenario`; returns `next_page_token` when another page exists (`null` on the last page)

Per-request `scenario` overrides `SUPPLIER_API_DEFAULT_SCENARIO`.

```bash
uv run --package supplier_api pytest packages/supplier_api/tests
```
