---
name: supplier-sync-assessment
description: >-
  Guides implementation of the supplier-sync Backend Developer Technical Assessment:
  mock supplier import API, FastAPI endpoints, Supabase/PostgreSQL upserts with
  organisation isolation, import status tracking (Pending/Processing/Completed/Failed),
  retries, and tasks 1–6. Use when working on supplier-sync assessment features,
  import pipelines, RLS, org-scoped auth, or submission requirements for this project.
disable-model-invocation: false
---

# Supplier Sync — Technical Assessment

**Full requirements:** Read [references/assessment-spec.md](references/assessment-spec.md) before implementing or reviewing assessment work.

## Tech stack

Python · FastAPI · Supabase · PostgreSQL · REST (no frontend).

## Repo map

| Path                    | Purpose                                                                                          |
| ----------------------- | ------------------------------------------------------------------------------------------------ |
| `packages/supplier`     | Shared supplier contract: Pydantic models/enums (aligned with DB), Polyfactory + Faker factories |
| `packages/supplier_api` | Standalone FastAPI **mock external supplier** (no Supabase/auth); in-memory catalog, scenarios   |
| `packages/api`          | Product/import FastAPI app; **httpx client** to `SUPPLIER_BASE_URL` (types from `supplier`)      |
| `packages/db`           | Supabase helpers                                                                                 |
| `packages/engine`       | Fetch supplier → enqueue (`ENGINE_SUPPLIER_ID`); worker scaffold                                 |
| `supabase/migrations/`  | Schema, RLS policies                                                                             |

Local run: see root `README.md` (`uv sync --all-packages --all-groups`, `supabase db reset`, `uv run --package api api-dev` on port 8000, `uv run --package supplier_api supplier-api-dev` on port 8001).

## Task checklist

1. **External API** — Mock supplier client; per-record validation; skip invalid with recorded reasons; continue valid rows.
2. **DB updates** — Natural key: organisation + supplier + external product id; newer-wins; no overwrite from older/identical payloads.
3. **Failures** — Limited retries for transient errors; permanent failures recorded; clear retry vs permanent distinction.
4. **Import tracking** — Import id, org, supplier, timestamps, status enum, processed/skipped counts, errors; authorized status API; document crash recovery (design note OK).
5. **Security** — Multi-tenant RLS + backend auth; org derived from authenticated user, never from untrusted request fields; cross-org denial tests.
6. **Tests & ops** — Coverage for success, duplicates/stale data, invalid records, API failures, unauthorized access; brief production notes (background jobs, recovery, monitoring, new suppliers).

## Non-negotiables

- Natural key: **organisation + supplier + external product id**.
- **Newer-wins** updates only; stale/identical must not clobber newer rows.
- **Per-record validation** with explicit skip reasons.
- **Limited retries** for transient external failures.
- **Import operation** lifecycle and statuses tracked end-to-end.
- **Auth-derived organisation** — verify user; do not trust org id from the client body or query alone.
- **Tests required** for submission (see Task 6).

## Concurrent updates

Implementation must **document how simultaneous imports behave** (same org/supplier, overlapping runs, race on upsert). Code and/or README should state the chosen strategy; refine as the design solidifies.

**Agent guidance:** [postgres-worker-concurrency](../postgres-worker-concurrency/SKILL.md) (newer-wins `ON CONFLICT`, advisory/`FOR UPDATE` locks, `SKIP LOCKED` for job claiming).

## Decisions / progress

<!-- Candidate: record architecture choices, task completion, and open questions here. -->

- **Incremental sync / backfill (intent vs this repo):** Assessment submission shipped quickly; production-style incremental sync is spelled out in [quickbooks-integration](https://github.com/Nabhag8848/quickbooks-integration) (`reference.md`: per-account sync state, resumable backfill, `last_successful_sync_time`, disconnect recovery). **supplier-sync** v0 engine does full paginated catalog → PGMQ → worker upsert; no sync cursor table or `updated_since` supplier API yet.
- **Uv workspace dev:** `[project.scripts]` with unique names (`api-dev`, `supplier-api-dev` → `api.cli:dev` / `supplier_api.cli:dev` / `python -m fastapi dev --entrypoint …`); ports from `API_PORT` / `SUPPLIER_API_PORT` in workspace-root `.env`. Alt: `uv run --package api python -m api`. Do not use `[tool.uv.scripts]` (unsupported) or duplicate script name `dev` (shared `.venv` collision). Root `pyproject.toml` has no `[tool.fastapi]` entrypoint (two FastAPI apps).
- **Supplier integration layout:** Three workspace packages:
  - **`packages/supplier`** (`supplier`): shared contract—`enums.py`; `models/products.py` (`SupplierProduct`, `ProductSearchResponse`); `models/ingest.py` (`SupplierIngestMessage`); `seed_ids.py` (`LOGITECH_SUPPLIER_ID` ↔ `seed.sql`); `factories/` (`_faker.py` + `SupplierProductFactory`). Public exports in `supplier.__init__`. Models/enums aligned with `supplier_sync.products` (`source_id` ← JSON `id`, etc.).
  - **`packages/supplier_api`**: layered mock app—`main.create_app()`; `routers/` (health, search); `services/product_search.py`; `infrastructure/catalog.py`; `config/settings.py`; `mock/` (scenarios, transient). Dev server port **8001** (`uv run --package supplier_api supplier-api-dev`): `GET /v1/products/search`, `GET /health`; scenario query/env unchanged.
  - **`packages/api`**: product/import API only—**httpx client** calling `SUPPLIER_BASE_URL`; imports types from `supplier`; **no** mock supplier routes in the main app.
- **Supplier API progress:** mock search endpoint, catalog store, scenarios, and `supplier_api` pytest coverage in place; **pending:** httpx client in `packages/api`, import worker, validation/skip-reason mapping.
- **Mock data (community agent skills):** [polyfactory](../polyfactory/SKILL.md) ([litestar-org/litestar-skills](https://github.com/litestar-org/litestar-skills)), [faker-data](../faker-data/SKILL.md) ([testland/qa](https://github.com/testland/qa)). Library docs: [Polyfactory](https://polyfactory.litestar.dev/), [Faker](https://faker.readthedocs.io/en/master/). No project-owned duplicates of those skills.
- **Concurrency docs:** Product writes use `supplier_sync.upsert_products_batch` — `ON CONFLICT (supplier_id, source_id)` with newer-wins `WHERE` on `source_updated_at` (org column pending). See [postgres-worker-concurrency](../postgres-worker-concurrency/SKILL.md).
- **Schema (products prototype):** `20261213141300_create_products.sql` — objects live in PostgreSQL schema `supplier_sync` (UI name: supplier-sync), not `public`: `supplier_sync.products` with UUID `id`, TEXT `source_id` (external id), enums `product_category` / `product_availability`, `price >= 0`, timestamps including `last_updated_at` via trigger in `supplier_sync`. PostgREST exposes `supplier_sync` via `[api].schemas` in `supabase/config.toml`.
- **Schema (suppliers + seed):** `20261213142000_create_suppliers.sql` — `supplier_sync.suppliers` (`id`, unique `name`); `products.supplier_id` NOT NULL FK → `suppliers`. `supabase/seed.sql` seeds ~12 manufacturer/brand names (Logitech, Samsung, Nike, etc.)—not retail marketplaces—with stable dev UUIDs `…440001`–`…44000c`; `[db.seed]` enabled in `config.toml` (runs on `supabase db reset`). Still pending: `organisation_id`, composite unique (organisation + supplier + external id), RLS/table grants.
- **Supabase Queues:** `pgmq_public` send / `send_batch` / read / archive / `archive_batch` on `supplier_ingest`. `PgmqQueue`: `send_ingest_batch`, `read`, `archive_batch`; env `SUPPLIER_QUEUE_*`.
- **Engine package (`packages/engine`):** v0 `engine-dev` — paginated fetch → `SupplierProduct.model_validate` → `send_ingest_batch` per search page; `supplier_http.SupplierSearchFetcher` (**429** sleep `Retry-After`; **503** → `SupplierUnavailableExceeded`); `run.serve` logs incomplete fetch; no skip/import counts in engine.
- **Validation split:** Queue carries `SupplierIngestMessage` (`product` = supplier search row shape). **Engine** assumes API schema matches the contract: map each search `items[]` entry into `SupplierIngestMessage.from_search_item` (no per-row validation, no skip accounting). **Worker** owns `SupplierProduct` / business validation, skip reasons (e.g. `invalid_rows`), newer-wins upsert, duplicates/stale, and import counts.
- **Queue message:** `supplier.SupplierIngestMessage`; workers use `payload.product`.
