-- Batch send wrapper for PostgREST (pgmq.send_batch queue_name, msgs jsonb[]).

CREATE OR REPLACE FUNCTION pgmq_public.send_batch(queue_name text, messages jsonb)
RETURNS SETOF bigint
LANGUAGE sql
SECURITY DEFINER
SET search_path = pgmq, public
AS $$
  SELECT * FROM pgmq.send_batch(
    queue_name,
    COALESCE(ARRAY(SELECT jsonb_array_elements(messages)), ARRAY[]::jsonb[])
  );
$$;

GRANT EXECUTE ON FUNCTION pgmq_public.send_batch(text, jsonb) TO postgres, service_role;