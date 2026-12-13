-- Merge worker upsert outcome into each in-flight message, then batch archive.

CREATE OR REPLACE FUNCTION pgmq_public.archive_ingest_batch(queue_name text, records jsonb)
RETURNS SETOF bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pgmq, public
AS $$
DECLARE
  rec jsonb;
  msg_id bigint;
  qtable text := pgmq.format_table_name(queue_name, 'q');
  row_metadata jsonb;
  archived_ids bigint[] := '{}'::bigint[];
BEGIN
  IF records IS NULL OR jsonb_array_length(records) = 0 THEN
    RETURN;
  END IF;

  FOR rec IN SELECT value FROM jsonb_array_elements(records) AS t(value)
  LOOP
    msg_id := (rec->>'message_id')::bigint;
    row_metadata := jsonb_strip_nulls(
      jsonb_build_object(
        'outcome', rec->>'outcome',
        'skip_reason', rec->>'skip_reason',
        'product_id', rec->>'product_id',
        'incoming_source_updated_at', rec->>'incoming_source_updated_at',
        'existing_source_updated_at', rec->>'existing_source_updated_at'
      )
    );

    EXECUTE format(
      $q$
      UPDATE pgmq.%I
      SET message = message || jsonb_build_object('metadata', $2::jsonb)
      WHERE msg_id = $1
      $q$,
      qtable
    )
    USING msg_id, row_metadata;

    archived_ids := archived_ids || msg_id;
  END LOOP;

  IF coalesce(array_length(archived_ids, 1), 0) = 0 THEN
    RETURN;
  END IF;

  RETURN QUERY SELECT * FROM pgmq.archive(queue_name, archived_ids);
END;
$$;

GRANT EXECUTE ON FUNCTION pgmq_public.archive_ingest_batch(text, jsonb) TO postgres, service_role;