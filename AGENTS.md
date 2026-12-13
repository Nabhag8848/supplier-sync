# AGENTS.md

## Project

**supplier-sync** — Backend for **External Supplier Data Integration** (technical assessment). The service pulls product data from external suppliers, validates and upserts into PostgreSQL (Supabase), tracks import operations, and enforces multi-tenant isolation per organisation.

## Before implementing

Read these in full — they are the source of truth for requirements and checklist:

1. [`.agents/skills/supplier-sync-assessment/SKILL.md`](.agents/skills/supplier-sync-assessment/SKILL.md)
2. [`.agents/skills/supplier-sync-assessment/references/assessment-spec.md`](.agents/skills/supplier-sync-assessment/references/assessment-spec.md)

Record architecture choices, task completion, and open questions in the skill’s **Decisions / progress** section (not scattered across random docs).

## Tech stack

- **Python** — workspace managed with **uv**
- **FastAPI** — REST API (`packages/api`)
- **Supabase** — local/cloud Postgres, migrations, RLS
- **PostgreSQL** — schema and policies in `supabase/migrations/`

No frontend.

## Repository layout

| Path                    | Purpose                                                                                     |
| ----------------------- | ------------------------------------------------------------------------------------------- |
| `packages/supplier`     | Shared supplier contract: Pydantic models/enums (DB-aligned), Polyfactory + Faker factories |
| `packages/supplier_api` | Standalone mock external supplier FastAPI (separate port; no Supabase/auth)                 |
| `packages/api`          | Product/import FastAPI app; httpx client to `SUPPLIER_BASE_URL`; API tests                  |
| `packages/db`           | Supabase helpers, DB-oriented tests                                                         |
| `packages/queue`        | Shared `PgmqQueue` (API enqueue + worker dequeue) over `pgmq_public`                        |
| `packages/engine`       | Fetch supplier catalog → enqueue; `ENGINE_SUPPLIER_ID` (default Logitech seed UUID)         |
| `packages/worker`       | PGMQ dequeue worker (`WORKER_BATCH_SIZE`, print/archive v0)                                 |
| `supabase/migrations/`  | Versioned DDL, RLS policies                                                                 |
| `supabase/seed.sql`     | Dev seed data (runs on `supabase db reset`)                                                 |

## Quick commands

From repo root (see `README.md` for detail):

```bash
# Dependencies (api + db dev tools)
uv sync --all-packages --all-groups

# Database (after: brew install supabase/tap/supabase, supabase start)
cp .env.example .env   # fill keys after supabase start — needed for packages/db
supabase db reset      # migrations

# API (main app, port 8000 — `uv run --package api api-dev`)
uv run --package api api-dev

# Mock external supplier (port 8001 — `uv run --package supplier_api supplier-api-dev`; SUPPLIER_BASE_URL in .env)
uv run --package supplier_api supplier-api-dev

# Import engine (fetch supplier → PGMQ enqueue)
uv run --package engine engine-dev

# Ingest worker (PGMQ read → print → archive)
uv run --package worker worker-dev

uv run --package api pytest packages/api/tests
uv run --package supplier_api pytest packages/supplier_api/tests
uv run --package db pytest packages/db/tests
```

`GET /health` and `/docs` on each app when its dev server is running.

## Implementation priorities

Align with the assessment spec and skill checklist:

1. **Reliable upserts** — Natural key: organisation + supplier + external product id; **newer-wins** only; document concurrent import behavior.
2. **RLS / org isolation** — Auth-derived organisation; never trust org id from untrusted request fields; cross-org denial tests.
3. **Retries & failures** — Limited retries for transient supplier errors; permanent failures recorded with clear distinction.
4. **Import tracking** — Import id, org, supplier, timestamps, status (`Pending` / `Processing` / `Completed` / `Failed`), counts, errors; authorized status API; crash recovery design note.
5. **Tests** — Success, duplicates/stale data, invalid records, API failures, unauthorized access; brief production readiness notes.

## Agent skills in this repo

Additional skills under `.agents/skills/` (FastAPI, Supabase, pytest, uv, etc.) can be used when relevant; the **supplier-sync-assessment** skill is mandatory for assessment work.

For **concurrency and worker conflicts** (asyncio vs threads vs processes, same-row Postgres races):

- **[postgres-worker-concurrency](.agents/skills/postgres-worker-concurrency/SKILL.md)** — import workers, newer-wins upserts, locking patterns; start here for assessment concurrent-import documentation.
- **[async-python-patterns](.agents/skills/async-python-patterns/SKILL.md)** — asyncio, thread pools, when to stay sync vs async in FastAPI.
- **[python-background-jobs](.agents/skills/python-background-jobs/SKILL.md)** — background workers, idempotency, job state.
- **[supabase-postgres-best-practices](.agents/skills/supabase-postgres-best-practices/SKILL.md)** — especially `references/lock-*.md` and `references/data-upsert.md`.

For **mock supplier data** (community skills — do not hand-author duplicate SKILL.md files; pinned in `skills-lock.json`):

- **[polyfactory](.agents/skills/polyfactory/SKILL.md)** — from [litestar-org/litestar-skills](https://github.com/litestar-org/litestar-skills); Pydantic `ModelFactory`, `Use`, pytest plugin. Docs: [polyfactory.litestar.dev](https://polyfactory.litestar.dev/).
- **[faker-data](.agents/skills/faker-data/SKILL.md)** — from [testland/qa](https://github.com/testland/qa); Python `faker` providers, locales, seeds (pair with Polyfactory `Use(...)`). Docs: [faker.readthedocs.io](https://faker.readthedocs.io/en/master/).

Reinstall: `npx skills add litestar-org/litestar-skills@polyfactory -a cursor` and `npx skills add testland/qa@faker-data -a cursor`.
