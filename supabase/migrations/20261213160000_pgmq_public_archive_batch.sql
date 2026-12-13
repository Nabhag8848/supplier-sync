-- Batch archive wrapper for PostgREST (pgmq.archive queue_name, msg_ids bigint[]).

CREATE OR REPLACE FUNCTION pgmq_public.archive_batch(queue_name text, message_ids bigint[])
RETURNS SETOF bigint
LANGUAGE sql
SECURITY DEFINER
SET search_path = pgmq, public
AS $$
  SELECT * FROM pgmq.archive(queue_name, message_ids);
$$;

GRANT EXECUTE ON FUNCTION pgmq_public.archive_batch(text, bigint[]) TO postgres, service_role;