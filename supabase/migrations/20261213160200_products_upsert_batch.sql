-- Natural key (org pending): supplier + external source_id. Batch newer-wins upsert for workers.

CREATE UNIQUE INDEX IF NOT EXISTS products_supplier_id_source_id_key
  ON supplier_sync.products (supplier_id, source_id);

CREATE OR REPLACE FUNCTION supplier_sync.upsert_products_batch(p_rows jsonb)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = supplier_sync, public
AS $$
DECLARE
  v_attempted bigint;
  v_touched bigint;
BEGIN
  IF p_rows IS NULL OR jsonb_array_length(p_rows) = 0 THEN
    RETURN jsonb_build_object('attempted', 0, 'touched', 0, 'skipped', 0);
  END IF;

  v_attempted := jsonb_array_length(p_rows);

  WITH input_data AS (
    SELECT
      (row->>'supplier_id')::uuid AS supplier_id,
      row->>'source_id' AS source_id,
      row->>'name' AS name,
      (row->>'category')::supplier_sync.product_category AS category,
      (row->>'price')::numeric(12, 2) AS price,
      (row->>'availability')::supplier_sync.product_availability AS availability,
      (row->>'source_created_at')::timestamptz AS source_created_at,
      (row->>'source_updated_at')::timestamptz AS source_updated_at
    FROM jsonb_array_elements(p_rows) AS row
  ),
  upserted AS (
    INSERT INTO supplier_sync.products (
      supplier_id,
      source_id,
      name,
      category,
      price,
      availability,
      source_created_at,
      source_updated_at
    )
    SELECT
      supplier_id,
      source_id,
      name,
      category,
      price,
      availability,
      source_created_at,
      source_updated_at
    FROM input_data
    ON CONFLICT (supplier_id, source_id)
    DO UPDATE SET
      name = EXCLUDED.name,
      category = EXCLUDED.category,
      price = EXCLUDED.price,
      availability = EXCLUDED.availability,
      source_created_at = EXCLUDED.source_created_at,
      source_updated_at = EXCLUDED.source_updated_at
    WHERE supplier_sync.products.source_updated_at IS NULL
       OR EXCLUDED.source_updated_at > supplier_sync.products.source_updated_at
    RETURNING id
  )
  SELECT count(*)::bigint INTO v_touched FROM upserted;

  RETURN jsonb_build_object(
    'attempted', v_attempted,
    'touched', v_touched,
    'skipped', v_attempted - v_touched
  );
END;
$$;

GRANT EXECUTE ON FUNCTION supplier_sync.upsert_products_batch(jsonb) TO postgres, service_role;