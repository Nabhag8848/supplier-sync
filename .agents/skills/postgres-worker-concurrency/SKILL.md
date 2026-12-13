---
name: postgres-worker-concurrency
description: >-
  Python concurrency (asyncio, threads, processes) and PostgreSQL conflict
  patterns for import workers and FastAPI: same-row races, newer-wins upserts,
  SELECT FOR UPDATE, advisory locks, SKIP LOCKED job queues, deadlocks, and
  short transactions. Use when designing or debugging concurrent imports,
  background workers, multi-worker upserts, row-level locking, or documenting
  simultaneous supplier-sync imports for the technical assessment.
disable-model-invocation: false
---

# Postgres worker concurrency (supplier-sync)

Guidance for **multiple workers, threads, or asyncio tasks** that touch the same PostgreSQL rows—especially **product upserts** keyed by organisation + supplier + external product id.

Also load:

- [async-python-patterns](../async-python-patterns/SKILL.md) — asyncio vs threads vs multiprocessing in Python
- [python-background-jobs](../python-background-jobs/SKILL.md) — job state, idempotency, at-least-once workers
- [supabase-postgres-best-practices](../supabase-postgres-best-practices/SKILL.md) — lock and upsert reference rules

## Python: asyncio vs threads vs processes

| Model | Use in this project | Caveat |
|-------|---------------------|--------|
| **asyncio** | FastAPI request handlers; concurrent supplier HTTP fetches; async DB drivers if used | One process shares one event loop—CPU-heavy work blocks the loop unless offloaded |
| **Threads** | FastAPI `def` routes and sync DB clients (run in a thread pool); `asyncio.to_thread()` for short blocking calls | GIL limits CPU parallelism; fine for I/O-bound DB/network; watch connection-pool sizing |
| **Processes** | Separate import worker processes (Celery/RQ/multiprocessing) | Higher isolation; each process needs its own DB pool; use for CPU-bound transforms, not for sharing in-memory state |

**supplier-sync defaults:** async API + **short DB transactions** per batch or per record; optional **background worker process(es)** for long imports. Do not hold a transaction open while calling the supplier API.

**Connection pools:** With `N` API workers × `M` background workers, total open connections must stay within Postgres limits. See [conn-pooling](../supabase-postgres-best-practices/references/conn-pooling.md) and [conn-limits](../supabase-postgres-best-practices/references/conn-limits.md).

## Where conflicts happen

1. **Job queue** — two workers claim or process the same import job (coordination).
2. **Product row** — two imports (or two workers in one import) upsert the same natural key at once (data correctness).
3. **Import status row** — concurrent status/counter updates (lost updates).

Treat these separately: queue locking does not replace **newer-wins** product semantics.

## PostgreSQL patterns for the same row

### 1. Atomic upsert (baseline)

Always prefer a single `INSERT ... ON CONFLICT` instead of SELECT-then-INSERT. See [data-upsert](../supabase-postgres-best-practices/references/data-upsert.md).

For **newer-wins**, the conflict action must compare a monotonic **source timestamp** (or version) and only apply `excluded.*` when the incoming row is strictly newer:

```sql
-- Illustrative: unique (organisation_id, supplier_id, external_product_id)
INSERT INTO products (
  organisation_id, supplier_id, external_product_id,
  name, price, supplier_updated_at, updated_at
) VALUES ($1, $2, $3, $4, $5, $6, now())
ON CONFLICT (organisation_id, supplier_id, external_product_id)
DO UPDATE SET
  name = EXCLUDED.name,
  price = EXCLUDED.price,
  supplier_updated_at = EXCLUDED.supplier_updated_at,
  updated_at = now()
WHERE products.supplier_updated_at IS NULL
   OR EXCLUDED.supplier_updated_at > products.supplier_updated_at;
```

- Rows not updated by `WHERE` still “win” for stale/identical payloads (assessment requirement).
- Document that **statement order** between two concurrent commits is undefined; the `WHERE` clause ensures only the newer `supplier_updated_at` persists.

### 2. Optimistic concurrency (version / timestamp)

- **Compare-and-swap:** `UPDATE ... WHERE id = $1 AND supplier_updated_at = $expected` — detect lost updates; retry or count as skipped.
- **Row version column:** increment on each successful write; conflict if `version != expected`.
- Good when you want explicit “skipped because stale” metrics without blocking peers.

### 3. Pessimistic row lock (`SELECT ... FOR UPDATE`)

Lock the product row (or parent) for the duration of the transaction while you read supplier fields and write:

```sql
BEGIN;
SELECT id, supplier_updated_at
FROM products
WHERE organisation_id = $1 AND supplier_id = $2 AND external_product_id = $3
FOR UPDATE;
-- apply newer-wins in application or follow-up UPDATE
COMMIT;
```

- Serialize writers on that row; reduces race complexity at the cost of waits.
- Keep transactions **short** — see [lock-short-transactions](../supabase-postgres-best-practices/references/lock-short-transactions.md).
- Lock rows in a **consistent order** when touching multiple products in one transaction — see [lock-deadlock-prevention](../supabase-postgres-best-practices/references/lock-deadlock-prevention.md).

### 4. Advisory locks (application-level serialization)

When you must ensure only one worker processes **a scope** (e.g. one import id, or one org+supplier pair) without a dedicated lock table:

- Session: `pg_advisory_lock(hashtext(...))` / `pg_advisory_unlock`
- Transaction: `pg_advisory_xact_lock(hashtext(...))` (released on commit)

See [lock-advisory](../supabase-postgres-best-practices/references/lock-advisory.md). Prefer **xact** locks around the critical section when using connection pooling (PgBouncer transaction mode).

Example scopes for supplier-sync:

- `import:{import_id}` — single active processor for one import operation
- `catalog:{organisation_id}:{supplier_id}` — optional: serialize all writes for one supplier catalog (heavy; use only if required)

### 5. `SKIP LOCKED` (work queues, not product rows)

For **pending import jobs** or work items, use `FOR UPDATE SKIP LOCKED` so workers do not block each other. See [lock-skip-locked](../supabase-postgres-best-practices/references/lock-skip-locked.md).

Do not use SKIP LOCKED to “merge” two product upserts—claim **jobs**, then apply upsert/newer-wins on products.

## Assessment: concurrent imports (same natural key)

**Requirement:** Document how simultaneous imports behave (same org/supplier, overlapping runs, races on upsert).

Recommended story for submission (pick one primary strategy and state it in README + this repo’s assessment skill progress):

| Strategy | Behavior | When to choose |
|----------|----------|----------------|
| **Conditional `ON CONFLICT` + `supplier_updated_at`** | Last committed newer payload wins; stale writes no-op | Default; minimal locking; good for high throughput |
| **Advisory lock per org+supplier** | Imports for same supplier serialized; simpler reasoning | Few concurrent imports per supplier; acceptable latency |
| **Row `FOR UPDATE` per product** | Strong per-product ordering | Low product volume or complex merge rules |

**Overlapping imports:** Two imports may process the same external product id. Counts (processed/skipped) should reflect per-record outcomes; product table must still satisfy newer-wins.

**Testing ideas:**

- Two parallel import runs with alternating newer/stale payloads for one external id; assert final row matches newest `supplier_updated_at`.
- Optional: concurrent `pytest` with threads or two async tasks hitting the same natural key.
- Cross-org: same external id under different organisations must remain isolated (RLS + separate rows).

## Worker checklist

1. Claim work with **SKIP LOCKED** (or single-job advisory lock), not blind `UPDATE` races.
2. Upsert products with **atomic** SQL and explicit **newer-wins** predicate.
3. Keep supplier HTTP **outside** open transactions.
4. Bound retries; distinguish transient DB deadlocks (retry) vs permanent validation errors (record skip).
5. Record the chosen concurrent-import strategy in **Decisions / progress** in [supplier-sync-assessment](../supplier-sync-assessment/SKILL.md).

## Quick decision flow

```mermaid
flowchart TD
  A[Concurrent writers?] --> B{Same row / natural key?}
  B -->|No| C[SKIP LOCKED or partition work]
  B -->|Yes| D{Need strict serialization?}
  D -->|No| E[ON CONFLICT + newer timestamp WHERE]
  D -->|Yes| F[FOR UPDATE or advisory xact lock]
  E --> G[Short transaction + document behavior]
  F --> G
```