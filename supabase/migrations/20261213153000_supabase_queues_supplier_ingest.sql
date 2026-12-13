-- PGMQ basic queue + PostgREST wrappers (https://supabase.com/docs/guides/queues).
-- No RLS on queue tables yet; backend uses service_role via packages/queue.

CREATE EXTENSION IF NOT EXISTS pgmq;

SELECT pgmq.create('supplier_ingest');

CREATE SCHEMA IF NOT EXISTS pgmq_public;
GRANT USAGE ON SCHEMA pgmq_public TO postgres, service_role;
GRANT USAGE ON SCHEMA pgmq TO postgres, service_role;
GRANT ALL ON ALL TABLES IN SCHEMA pgmq TO postgres, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA pgmq GRANT ALL ON TABLES TO postgres, service_role;

CREATE OR REPLACE FUNCTION pgmq_public.send(
  queue_name text,
  message jsonb,
  sleep_seconds integer DEFAULT 0
)
RETURNS SETOF bigint
LANGUAGE sql
SECURITY INVOKER
SET search_path = pgmq, public
AS $$
  SELECT * FROM pgmq.send(queue_name, message, sleep_seconds);
$$;

CREATE OR REPLACE FUNCTION pgmq_public.read(
  queue_name text,
  sleep_seconds integer,
  n integer
)
RETURNS SETOF pgmq.message_record
LANGUAGE sql
SECURITY INVOKER
SET search_path = pgmq, public
AS $$
  SELECT *
  FROM pgmq.read(queue_name, sleep_seconds, n, '{}'::jsonb);
$$;

CREATE OR REPLACE FUNCTION pgmq_public.archive(queue_name text, message_id bigint)
RETURNS boolean
LANGUAGE sql
SECURITY INVOKER
SET search_path = pgmq, public
AS $$
  SELECT pgmq.archive(queue_name, message_id);
$$;

GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA pgmq_public TO postgres, service_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA pgmq TO postgres, service_role;