# supplier-sync

Keep your product catalog in sync with external suppliers: pull paginated catalogs over HTTP, buffer work on a Postgres-backed queue, and upsert into a single source of truth with **newer-wins** semantics so stale supplier snapshots never overwrite fresher data.

Built as a **Backend Developer technical assessment** — Python 3.12, FastAPI, Supabase/Postgres, no frontend. Full requirements: [assessment-spec.md](.agents/skills/supplier-sync-assessment/references/assessment-spec.md).

> **Note:** This repo was finished in a hurry while I caught up with fever over a weekend; it is not the complete design I would lead with for production incremental sync. For the backfill + incremental model I actually intended—resumable per-connection sync state, oldest-first initial pagination, anchoring `last_successful_sync_time` before `updated_since`-style incremental runs, and recovery after disconnect mid-backfill—see [quickbooks-integration](https://github.com/Nabhag8848/quickbooks-integration) ([`reference.md`](https://github.com/Nabhag8848/quickbooks-integration/blob/main/reference.md)). **supplier-sync** here is a full-catalog fetch → queue → newer-wins upsert path without persisted cursors or supplier-side incremental filters yet.

---

<img width="1656" height="1173" alt="Screenshot 2026-12-14 at 12 41 30 AM" src="https://github.com/user-attachments/assets/540b6181-e238-46db-b972-c01b73366fc7" />
<img width="1515" height="1173" alt="Screenshot 2026-12-14 at 12 39 05 AM" src="https://github.com/user-attachments/assets/158f8201-a390-4570-9455-f470e26ce771" />


## At a glance

|                 |                                                                                                       |
| --------------- | ----------------------------------------------------------------------------------------------------- |
| **Ingest path** | Mock supplier HTTP → import engine → queue → worker → database                                        |
| **Read path**   | REST API loads products from the same database                                                        |
| **Consistency** | Newer-wins on supplier `updated_at`; unique per supplier + external product ID today                  |
| **Resilience**  | Rate-limit and outage retries on fetch; at-least-once queue with idempotent writes                    |
| **Shipped**     | Ingest pipeline, batch upsert RPC, product read API, mock failure scenarios, tests on core paths      |
| **Next**        | `organisation_id` + RLS, Supabase JWT on API, worker-side invalid-row skips (see [Roadmap](#roadmap)) |

---

## Quick start

**Requires:** Python 3.12+, [uv](https://docs.astral.sh/uv/), [Supabase CLI](https://supabase.com/docs/guides/cli), Docker (for `supabase start`).

```bash
uv sync --all-packages --all-groups
cp .env.example .env
supabase start          # copy Project URL + keys into .env
supabase db reset       # migrations + supplier seed
```

Root `.env` is required for the database, queue, engine, and worker. The main API can answer `GET /health` without Supabase configured.

**Run the stack locally** (four terminals):

| Command                                          | Port | Role                                                                                      |
| ------------------------------------------------ | ---- | ----------------------------------------------------------------------------------------- |
| `uv run --package supplier_api supplier-api-dev` | 8001 | Mock external supplier ([`supplier_api`](packages/supplier_api/src/supplier_api/main.py)) |
| `uv run --package engine engine-dev`             | —    | Fetch catalog pages → enqueue ([`engine`](packages/engine/src/engine/run.py))             |
| `uv run --package worker worker-dev`             | —    | Dequeue → upsert → archive ([`worker`](packages/worker/src/worker/run.py))                |
| `uv run --package api api-dev`                   | 8000 | REST API ([`api`](packages/api/src/api/main.py), `/docs`)                                 |

**Smoke checks**

```bash
curl -s http://127.0.0.1:8001/health
curl -s "http://127.0.0.1:8001/v1/products/search?page_size=3" | head
curl -s http://127.0.0.1:8000/health
# After ingest has written rows:
# curl -s "http://127.0.0.1:8000/product/<uuid>"
```

**Tests** (from repo root):

```bash
uv run --package <name> pytest packages/<name>/tests
```

---

## Architecture

### How the pieces fit

Ingest and serving are deliberately separate. Fetching from a supplier is slow and failure-prone; writing to the database should stay steady and retryable. A queue sits between them so you can restart workers, scale poll concurrency, and survive supplier timeouts without holding database transactions open.

```
  ┌─────────────────┐     HTTP      ┌──────────────┐     PGMQ      ┌────────────┐
  │  Mock supplier  │ ◄──────────── │ Import       │ ────────────► │  Ingest    │
  │  (:8001)        │   paginated   │  engine      │  one msg /    │  worker    │
  └─────────────────┘   search      └──────────────┘  product row  └─────┬──────┘
                                                                           │
                                                                           ▼
  ┌─────────────────┐     read              ┌──────────────────────────────┴───┐
  │  REST API       │ ◄──────────────────── │  PostgreSQL (supplier_sync)      │
  │  (:8000)        │                       │  products · batch upsert RPC     │
  └─────────────────┘                       └──────────────────────────────────┘
```

```mermaid
flowchart TB
  subgraph external
    SA[Mock supplier API]
  end
  subgraph ingest
    EN[Import engine]
    Q[(PGMQ supplier_ingest)]
    WK[Ingest worker]
  end
  subgraph data
    PG[(supplier_sync schema)]
  end
  subgraph serve
    API[Main REST API]
  end
  SA -->|GET search pages| EN
  EN -->|enqueue| Q
  Q -->|read batch| WK
  WK -->|upsert_products_batch| PG
  API -->|get product by id| PG
```

### Import sequence

One scheduled engine run walks the full catalog (or until a non-retryable error). Each product on each page becomes one queue message ([`fetch_enqueue`](packages/engine/src/engine/fetch_enqueue.py) → [`PgmqQueue.send_ingest_batch`](packages/queue/src/supplier_queue/pgmq.py)). The worker processes messages in batches ([`worker.tick`](packages/worker/src/worker/tick.py)), applies the database upsert rules, then archives messages with outcome metadata ([`archive_ingest_batch`](supabase/migrations/20261213160500_pgmq_public_archive_ingest_batch.sql)).

```mermaid
sequenceDiagram
  participant S as Supplier HTTP
  participant E as Import engine
  participant Q as PGMQ queue
  participant W as Worker
  participant D as Postgres

  loop Each search page
    E->>S: GET /v1/products/search
    S-->>E: items + next_page_token
    E->>E: validate product shape
    E->>Q: send_batch (one message per item)
  end

  loop Worker poll
    W->>Q: read (visibility timeout)
    W->>D: upsert_products_batch
    D-->>W: per-row outcomes
    W->>Q: archive + metadata
  end
```

### Responsibilities

| Layer               | Responsibility                                                             | Code                                                                                                                                                                        |
| ------------------- | -------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Shared contract** | Single definition of supplier JSON, enums, and queue payload shape         | [`supplier`](packages/supplier/src/supplier/models/products.py) · [`SupplierIngestMessage`](packages/supplier/src/supplier/models/ingest.py)                                |
| **Mock supplier**   | In-memory catalog, pagination, configurable failure scenarios for dev/test | [`supplier_api`](packages/supplier_api/src/supplier_api/routers/search.py) · [`scenarios`](packages/supplier_api/src/supplier_api/mock/scenarios.py)                        |
| **Import engine**   | HTTP client with 429/503 handling, pagination, enqueue validated rows      | [`SupplierSearchFetcher`](packages/engine/src/engine/supplier_http.py) · [`fetch_enqueue`](packages/engine/src/engine/fetch_enqueue.py)                                     |
| **Queue**           | Durable buffer; visibility timeout enables redelivery after worker crash   | [`PgmqQueue`](packages/queue/src/supplier_queue/pgmq.py) · [PGMQ migrations](supabase/migrations/20261213153000_supabase_queues_supplier_ingest.sql)                        |
| **Worker**          | Batch read, call upsert RPC, log skips, archive with outcomes              | [`worker.tick`](packages/worker/src/worker/tick.py)                                                                                                                         |
| **Database**        | Schema, uniqueness, newer-wins upsert in one RPC (not app-scattered logic) | [`products` DDL](supabase/migrations/20261213141300_create_products.sql) · [`upsert_products_batch`](supabase/migrations/20261213160400_products_upsert_batch_outcomes.sql) |
| **REST API**        | Operator/customer HTTP surface on top of stored products                   | [`GET /product/{id}`](packages/api/src/api/routers/product.py) · [`ProductRepository`](packages/db/src/db/repositories/product_repository.py)                               |

### Runtime behavior (edge cases)

| Situation                         | What happens                                                                                                                                                        |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Same external ID imported again   | Compare supplier `updated_at`: update if newer, skip if identical or older                                                                                          |
| Two workers race on one product   | Postgres conflict + newer-wins; loser gets explicit skip outcome ([`upsert_products_batch`](supabase/migrations/20261213160400_products_upsert_batch_outcomes.sql)) |
| Supplier returns 429              | Wait per `Retry-After`, retry same page ([`supplier_http`](packages/engine/src/engine/supplier_http.py))                                                            |
| Supplier returns 503              | Retry up to 3 times per page, then abort fetch with logged error ([`supplier_http`](packages/engine/src/engine/supplier_http.py))                                   |
| Worker dies before archive        | Message becomes visible again; upsert remains safe on redelivery                                                                                                    |
| Invalid row mixed with valid rows | **In progress** — today a bad row can abort a page at enqueue; we will validate in the **worker** and skip bad rows while upserting the rest                        |
| Import “job”                      | **By design** — recurring engine schedule is the import run; no separate job table or status HTTP API for this submission                                           |

**Natural key today:** supplier ID + supplier’s product ID (`source_id`). **Target:** organisation + supplier + external ID, enforced in Postgres and RLS (see Roadmap).

---

## Data model

All application tables live in the PostgreSQL schema `supplier_sync` (exposed through Supabase/PostgREST per [`supabase/config.toml`](supabase/config.toml)).

### Entity relationship

```mermaid
erDiagram
  suppliers ||--o{ products : supplies
  suppliers {
    uuid id PK
    text name UK
  }
  products {
    uuid id PK
    uuid supplier_id FK
    text source_id
    text name
    product_category category
    numeric price
    product_availability availability
    timestamptz created_at
    timestamptz source_created_at
    timestamptz source_updated_at
    timestamptz last_updated_at
  }
```

### `suppliers`

Manufacturer/brand registry (seeded for local dev — Logitech, Samsung, Nike, etc. in [`supabase/seed.sql`](supabase/seed.sql)). Schema: [`create_suppliers`](supabase/migrations/20261213142000_create_suppliers.sql). The import engine attaches a configured supplier ID to every fetched row because external catalog JSON does not include it ([`ENGINE_SUPPLIER_ID`](packages/engine/src/engine/settings.py) / [`LOGITECH_SUPPLIER_ID`](packages/supplier/src/supplier/seed_ids.py)).

### `products`

DDL and constraints: [`create_products`](supabase/migrations/20261213141300_create_products.sql).

| Column                                      | Meaning                                                         |
| ------------------------------------------- | --------------------------------------------------------------- |
| `id`                                        | Internal UUID (returned by `GET /product/{id}`)                 |
| `supplier_id`                               | Which supplier this row belongs to                              |
| `source_id`                                 | Supplier’s own product identifier (JSON field `id` on the wire) |
| `name`, `category`, `price`, `availability` | Catalog attributes; enums and `price >= 0` enforced in DB       |
| `source_created_at`, `source_updated_at`    | Timestamps from the supplier payload                            |
| `last_updated_at`                           | Set whenever our row changes (trigger on update)                |

**Uniqueness (today):** `(supplier_id, source_id)`. **Planned:** `organisation_id` on products with `UNIQUE (organisation_id, supplier_id, source_id)` so the same supplier SKU can exist for different customers without collision.

### Queue message (conceptual)

Type definition: [`SupplierIngestMessage`](packages/supplier/src/supplier/models/ingest.py). Each queued unit carries:

- **Supplier ID** (internal UUID)
- **Product snapshot** — same fields as the supplier search API (`id`, `name`, `price`, category, availability, `created_at`, `updated_at`; see [`SupplierProduct`](packages/supplier/src/supplier/models/products.py))

After processing, archive metadata can include upsert **outcome** and **skip_reason** (for stale/identical/conflict cases).

### Upsert outcomes

Product **upserts are database work**: the worker does not loop `INSERT`/`UPDATE` in Python. It calls `ProductRepository.upsert_many`, which RPCs `supplier_sync.upsert_products_batch` with a JSON array of rows. All newer-wins logic (`INSERT` … `ON CONFLICT`, compare `source_updated_at`, per-row outcomes) lives in that Postgres function — see [`supabase/migrations/20261213160400_products_upsert_batch_outcomes.sql`](supabase/migrations/20261213160400_products_upsert_batch_outcomes.sql). The thin client wrapper (row shaping + parsing the RPC result) is in [`packages/db/src/db/repositories/product_repository.py`](packages/db/src/db/repositories/product_repository.py).

`upsert_products_batch` processes each batch atomically and returns per-row results:

| Outcome             | Meaning                                                             |
| ------------------- | ------------------------------------------------------------------- |
| `inserted`          | New natural key                                                     |
| `updated`           | Incoming snapshot was newer                                         |
| `skipped_identical` | Same `source_updated_at` as stored                                  |
| `skipped_stale`     | Incoming snapshot older than stored                                 |
| (conflict edge)     | `concurrent_newer_row_in_database` when another writer won the race |

Skip reasons are stable strings (e.g. `incoming_source_updated_at_older_than_existing`) for logs and future import accounting.

---

## HTTP APIs

### Main API (`API_PORT`, default 8000)

| Method | Path                    | Description                                     |
| ------ | ----------------------- | ----------------------------------------------- |
| `GET`  | `/health`               | Liveness                                        |
| `GET`  | `/product/{product_id}` | Stored product by internal UUID; 404 if missing |

Handler: [`product.py`](packages/api/src/api/routers/product.py). Response shape: [`ProductResponse`](packages/api/src/api/schemas/product.py). OpenAPI: `http://127.0.0.1:8000/docs`

**Authentication (target):** Supabase user JWT on each request, publishable Supabase client, queries scoped by RLS. **Today:** the API uses trusted server credentials for local development; we will switch to user-scoped clients before tenancy ships.

We do not expose “start import” or “import status” HTTP endpoints — imports are driven by the scheduled engine (see Roadmap).

### Mock supplier (`SUPPLIER_API_PORT`, default 8001)

| Method | Path                  | Description                                                                     |
| ------ | --------------------- | ------------------------------------------------------------------------------- |
| `GET`  | `/health`             | Liveness                                                                        |
| `GET`  | `/v1/products/search` | Paginated catalog; query `page_size`, `page_token`, `updated_since`, `scenario` |

OpenAPI: `http://127.0.0.1:8001/docs`

Search implementation: [`product_search`](packages/supplier_api/src/supplier_api/services/product_search.py). **Scenarios** (query param or `SUPPLIER_API_DEFAULT_SCENARIO`): `normal`, `empty`, `invalid_rows`, `transient_503`, `transient_429`, `multi_page` — defined in [`mock/scenarios`](packages/supplier_api/src/supplier_api/mock/scenarios.py) and [`mock/transient`](packages/supplier_api/src/supplier_api/mock/transient.py). See [`.env.example`](.env.example) for transient failure budget.

### Supplier JSON ↔ stored product

| Supplier search field      | Stored column                             |
| -------------------------- | ----------------------------------------- |
| `id`                       | `source_id`                               |
| `created_at`               | `source_created_at`                       |
| `updated_at`               | `source_updated_at` (used for newer-wins) |
| `category`, `availability` | Same enum values in Postgres              |

---

## Configuration

Key variables in repo-root `.env` (see [`.env.example`](.env.example) for full list; per-package defaults in [`engine/settings`](packages/engine/src/engine/settings.py), [`worker/settings`](packages/worker/src/worker/settings.py), [`queue/settings`](packages/queue/src/supplier_queue/settings.py), [`db/settings`](packages/db/src/db/settings.py), [`supplier_api/settings`](packages/supplier_api/src/supplier_api/config/settings.py)):

| Variable                                                                   | Used by                | Purpose                                               |
| -------------------------------------------------------------------------- | ---------------------- | ----------------------------------------------------- |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`          | db, queue, worker, api | Supabase clients (secret bypasses RLS — workers only) |
| `SUPPLIER_QUEUE_NAME`, `SUPPLIER_QUEUE_VISIBILITY_SECONDS`                 | queue, worker          | PGMQ queue `supplier_ingest`                          |
| `ENGINE_SUPPLIER_ID`, `ENGINE_PAGE_SIZE`, `ENGINE_IMPORT_INTERVAL_SECONDS` | engine                 | Which supplier to fetch and how often                 |
| `SUPPLIER_BASE_URL`                                                        | engine                 | Mock supplier base URL (e.g. `http://127.0.0.1:8001`) |
| `WORKER_BATCH_SIZE`, `WORKER_POLL_INTERVAL_SECONDS`                        | worker                 | Dequeue batching                                      |
| `API_PORT`, `SUPPLIER_API_PORT`                                            | api, supplier_api      | Dev server ports                                      |
| `SUPPLIER_API_CATALOG_SIZE`, `SUPPLIER_API_*_SCENARIO`                     | supplier_api           | Catalog size and default test behavior                |

Default engine supplier matches **Logitech** in [`supabase/seed.sql`](supabase/seed.sql) (`…440001`).

---

## Repository layout

| Path                                                                      | Purpose                              |
| ------------------------------------------------------------------------- | ------------------------------------ |
| [`packages/supplier`](packages/supplier/src/supplier/__init__.py)         | Shared models, enums, test factories |
| [`packages/supplier_api`](packages/supplier_api/src/supplier_api/main.py) | Mock supplier FastAPI app            |
| [`packages/engine`](packages/engine/src/engine/run.py)                    | Supplier HTTP fetch + enqueue        |
| [`packages/queue`](packages/queue/src/supplier_queue/pgmq.py)             | PGMQ client wrapper                  |
| [`packages/worker`](packages/worker/src/worker/run.py)                    | Queue consumer + upsert              |
| [`packages/db`](packages/db/src/db/client.py)                             | Supabase settings and repositories   |
| [`packages/api`](packages/api/src/api/main.py)                            | Main FastAPI app                     |
| [`supabase/migrations/`](supabase/migrations/)                            | Schema, queue, upsert RPC, grants    |
| [`supabase/seed.sql`](supabase/seed.sql)                                  | Dev supplier names + UUIDs           |

Per-package notes: [`api`](packages/api/README.md) · [`db`](packages/db/README.md) · [`engine`](packages/engine/README.md) · [`queue`](packages/queue/README.md) · [`supplier`](packages/supplier/README.md) · [`supplier_api`](packages/supplier_api/README.md) · [`worker`](packages/worker/README.md). Contributor map: [`AGENTS.md`](AGENTS.md).

---

## Stack

| Category    | Choices                                                       |
| ----------- | ------------------------------------------------------------- |
| Runtime     | Python 3.12+, uv workspace                                    |
| APIs        | FastAPI, Pydantic v2, pydantic-settings                       |
| Data        | PostgreSQL 15 (Supabase), supabase-py, schema `supplier_sync` |
| Queue       | Supabase Queues / PGMQ                                        |
| HTTP client | httpx (engine)                                                |
| Scheduling  | APScheduler (engine interval)                                 |
| Test data   | Polyfactory, Faker                                            |
| Quality     | pytest, pytest-asyncio, ruff                                  |

---

## Roadmap

These choices are fixed for how we will finish the assessment; sections below separate **what runs today** from **what we are building next**.

| Topic                    | Today                                                           | Target                                                                                                                                                                                  |
| ------------------------ | --------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Tenancy**              | Single shared catalog; uniqueness on `(supplier_id, source_id)` | `organisation_id` on products; composite unique key; **RLS** so rows are visible only to the owning org                                                                                 |
| **API auth**             | Service-role Supabase client in the API process                 | **Supabase Auth JWT** from the caller; publishable client; org taken from the token (never from the request body alone)                                                                 |
| **Invalid catalog rows** | **Engine validation can fail an entire page**                   | **Worker validates each message, skips invalid rows with a recorded reason, continues the batch**                                                                                       |
| **Import tracking**      | Logs + queue archive metadata                                   | **No import job entity** for this submission — the engine interval (`ENGINE_IMPORT_INTERVAL_SECONDS`) is the import schedule; crash recovery via PGMQ redelivery and idempotent upserts |
| **Cross-org tests**      | Not yet                                                         | Deny reads/writes across organisations once RLS and JWT wiring land                                                                                                                     |

---

## Assessment answers

Written for a reviewer who has not opened the repository. Where something is not in the running code yet, we state our intended behavior explicitly rather than implying it is already shipped.

### Task 1 — External API

**How we integrate with the mock supplier**

We run a standalone HTTP service that behaves like an external supplier catalog. It exposes a searchable, paginated product list. Our import side pulls that catalog page by page, using continuation tokens until there are no more results. Pagination, catalog size, and failure modes (rate limits, temporary outages, deliberately bad rows) are all configurable for local development and testing.

The fetcher and the mock API share the same product shape—ID, name, price, category, availability, and supplier timestamps—so we are not guessing field meanings at import time ([`SupplierProduct`](packages/supplier/src/supplier/models/products.py), mock [`search`](packages/supplier_api/src/supplier_api/routers/search.py), engine [`SupplierSearchFetcher`](packages/engine/src/engine/supplier_http.py)).

**How we validate each record**

Before a product enters the pipeline, we check that it matches the contract: required identifiers and names, non-negative price, allowed category and availability values, and sensible timestamps. The database applies its own constraints on price and enumerated fields as a second line of defense.

The mock supplier can include invalid rows (for example a negative price) so we can exercise failure paths manually.

**Continuing when some rows are invalid**

Not in production behavior yet. Today, if one row on a page fails validation at enqueue time, the whole page can fail. Our chosen approach is to push validation to the **worker**: dequeue each message, accept or reject it on its own merits, upsert valid rows, and skip invalid ones without blocking siblings in the same batch.

**Skip reasons for invalid rows**

**Stale or duplicate** data already returns machine-readable reasons from the upsert step; the worker attaches them when archiving queue messages.

**Invalid payloads** will get explicit skip reasons at worker validation time (not implemented yet). We are not adding a separate import job ledger for this submission; skip detail will live in worker logs and archive metadata until a future import API exists.

### Task 2 — Database updates

**Natural key: organisation, supplier, and external product ID**

We treat “this product for this customer from this supplier” as one logical row. The supplier’s product ID is our external key. **Shipped:** uniqueness on supplier + external ID. **Next:** add `organisation_id` and enforce `UNIQUE (organisation_id, supplier_id, source_id)` so tenants cannot clobber each other’s catalog lines.

**Newer data wins; stale or identical data does not overwrite**

Each upsert compares the supplier’s `updated_at` on the incoming row with what we already have. If the incoming snapshot is newer, we insert or update. If it is the same age, we skip and mark it as unchanged. If it is older, we skip and keep the row we already trust. All of this happens in one database operation per batch ([`upsert_products_batch`](supabase/migrations/20261213160400_products_upsert_batch_outcomes.sql) via [`ProductRepository.upsert_many`](packages/db/src/db/repositories/product_repository.py)) so the rules are consistent for every worker.

**Overlapping or concurrent imports**

Two imports can touch the same product at the same time. We rely on the database to serialize conflicts on the natural key and to apply the newer-wins rule on update. A worker that loses the race gets an explicit outcome (stale skip or “someone else wrote a newer row”) rather than silent corruption.

Messages may be delivered more than once from the queue. Re-processing the same payload is safe because applying the same or older snapshot again does not move the stored row backward.

We have not added application-level locks per import run. Concurrent scheduled fetches for the same supplier rely on database newer-wins; org-scoped RLS will further isolate tenants once `organisation_id` lands.

### Task 3 — Supplier failures

**When the supplier errors or is unreachable**

HTTP failures are classified so callers know what happened: unexpected status codes, network/transport problems, and “still unavailable after retries.” The import scheduler treats sustained unavailability as a partial run—it logs that the catalog fetch did not finish—rather than pretending the import succeeded.

**Retries for transient problems**

Rate limiting (HTTP 429) is handled by waiting for the supplier’s `Retry-After` guidance (with a short default if the header is missing), then requesting the same page again ([`SupplierSearchFetcher`](packages/engine/src/engine/supplier_http.py)).

Temporary unavailability (HTTP 503) is retried a small fixed number of times per page before we give up on that page and surface a clear error (same module; covered in [`test_supplier_http`](packages/engine/tests/test_supplier_http.py)).

We do not retry arbitrary error statuses; those are treated as requiring human or integration attention.

**Retryable vs permanent, and what we record**

429 and bounded 503 retries are retryable. Most other HTTP responses and hard connection failures are treated as permanent for that fetch attempt. Outcomes are visible in process logs. We are not persisting a separate import failure table for this submission; the next engine tick retries the schedule.

### Task 4 — Import tracking

**What we track per import**

We deliberately treat **a scheduled engine run** as the import unit, not a user-triggered job record. Each tick fetches pages for the configured supplier and enqueues one message per product ([`engine.run`](packages/engine/src/engine/run.py), [`fetch_enqueue`](packages/engine/src/engine/fetch_enqueue.py)). We do not store `Pending` / `Processing` / `Completed` rows in Postgres for this submission. Observability comes from engine and worker logs, plus per-message outcome metadata when queue work is archived ([`build_ingest_archive_records`](packages/worker/src/worker/tick.py)).

**Status API for authorized callers**

Not in scope for this submission. Callers use the product read API once data is written. Import progress is operational: watch engine logs for fetch completion and worker logs for upsert/skips. A future version could add job APIs; we prioritized reliable ingest and newer-wins writes first.

**Crash recovery**

The queue holds work until a worker explicitly finishes it. If a worker dies mid-batch, messages become visible again after the visibility timeout and another worker can retry. Product writes remain safe under newer-wins, so redelivery does not roll back good data. If the engine stops mid-catalog, messages already enqueued are still processed; the next scheduled tick continues paging from a fresh run (full idempotency on overlapping snapshots).

### Task 5 — Security

**Multi-tenant data and access control**

**Today:** ingest workers use service credentials that bypass RLS—appropriate for background processors. The customer-facing API is still on those trusted credentials locally. **Target:** `organisation_id` on catalog tables, RLS policies on `products` (and related tables), and the main API on the **publishable** Supabase client so every query runs as the authenticated role.

**Organisation from the authenticated user**

We will derive tenancy from the **Supabase Auth JWT** (organisation embedded in app metadata or a join table—not from a raw `organisation_id` field in JSON bodies or query strings). That matches the assessment rule: trust the verified identity, not client-supplied tenant IDs.

**Proving cross-organisation access is denied**

Not implemented yet. Once RLS and JWT wiring are in place, we will add tests that prove user A cannot read or mutate organisation B’s products. That work is queued behind the schema migration.

### Task 6 — Tests and production

**Test coverage**

We automated tests around the mock supplier ([`supplier_api/tests`](packages/supplier_api/tests/test_search.py)), the fetch client’s retry behavior ([`engine/tests/test_supplier_http.py`](packages/engine/tests/test_supplier_http.py)), queue send/read/archive ([`queue/tests`](packages/queue/tests/test_integration_pgmq.py)), mapping into the database upsert contract ([`db/tests/test_product_repository.py`](packages/db/tests/test_product_repository.py)), the worker’s batch flow ([`worker/tests/test_tick.py`](packages/worker/tests/test_tick.py)), shared validation on message shapes ([`supplier/tests`](packages/supplier/tests/test_ingest_message.py)), and the product read API ([`api/tests/test_product.py`](packages/api/tests/test_product.py)). Still to add: Postgres integration tests for duplicate/stale outcomes, worker-side invalid-row skips, and cross-organisation denial once RLS ships.

**Background imports in production**

Imports are designed as two long-running roles: one process repeatedly pulls supplier pages and enqueues work; another polls the queue, writes to Postgres, and acknowledges messages. That separation lets you scale fetch and write independently and matches how we run it locally.

**Recovery after partial failure**

If fetching stops mid-catalog, already-enqueued pages are still processed; unfetched pages are picked up on the next engine tick. If writing stops mid-batch, unacknowledged queue messages come back for another attempt. We are not building checkpointed “resume from page token” job state for this submission.

**Monitoring**

Today you rely on structured console output: enqueues, skips with reasons, supplier errors. Queue archive payloads retain per-message outcomes for later auditing. Metrics and alerting are not hooked up.

**Adding a new supplier**

Suppliers are registered in the database (seed data includes a fixed set of manufacturers for development). Pointing the import engine at a supplier means choosing that supplier’s ID in configuration. There is no self-service “register supplier” API yet.

### Submission

**How the backend is organised**

The system is split by responsibility: shared product definitions, a mock supplier for development, a fetcher that only talks HTTP and enqueues work, a queue in Postgres, workers that only drain the queue and write products, database access shared by API and workers, and a small REST API for operators and integrators. Data flows in one direction from supplier HTTP → queue → database; reads for the API come from the same product store.

**Duplicates, outdated catalog rows, and failures end to end**

Re-importing the same supplier product ID applies the newer-wins rules automatically. Identical snapshots are ignored; older snapshots are rejected with a recorded reason. Supplier downtime triggers retries within limits, then a visible incomplete fetch. Invalid rows will be isolated in the worker so valid neighbors still land.

**Production readiness**

We would ship today: database-owned upsert rules, queue-buffered ingest, supplier retry policy, and split fetch/write processes. Before multi-customer production we still need: organisation column + RLS, JWT-scoped API access, worker invalid-row handling, and observability beyond stdout. Local Supabase is the supported dev path for this repository.

**AI use**

We used AI tools to help draft and refactor code and documentation; we reviewed and edited the result manually before submission.
