-- Per-row upsert outcomes for import skip accounting (stale vs identical).

CREATE OR REPLACE FUNCTION supplier_sync.upsert_products_batch(p_rows jsonb)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = supplier_sync, public
AS $$
DECLARE
  v_result jsonb;
BEGIN
  IF p_rows IS NULL OR jsonb_array_length(p_rows) = 0 THEN
    RETURN jsonb_build_object(
      'summary',
      jsonb_build_object(
        'attempted', 0,
        'inserted', 0,
        'updated', 0,
        'skipped_stale', 0,
        'skipped_identical', 0
      ),
      'items', '[]'::jsonb
    );
  END IF;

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
  existing AS (
    SELECT
      p.supplier_id,
      p.source_id,
      p.id AS product_id,
      p.source_updated_at AS existing_source_updated_at
    FROM supplier_sync.products AS p
    INNER JOIN input_data AS i
      ON i.supplier_id = p.supplier_id AND i.source_id = p.source_id
  ),
  classified AS (
    SELECT
      i.*,
      e.product_id AS existing_product_id,
      e.existing_source_updated_at,
      CASE
        WHEN e.product_id IS NULL THEN 'write'
        WHEN e.existing_source_updated_at IS NULL THEN 'write'
        WHEN i.source_updated_at > e.existing_source_updated_at THEN 'write'
        WHEN i.source_updated_at = e.existing_source_updated_at THEN 'skipped_identical'
        ELSE 'skipped_stale'
      END AS pre_outcome
    FROM input_data AS i
    LEFT JOIN existing AS e
      ON e.supplier_id = i.supplier_id AND e.source_id = i.source_id
  ),
  written AS (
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
    FROM classified
    WHERE pre_outcome = 'write'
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
    RETURNING supplier_id, source_id, id AS product_id
  ),
  item_rows AS (
    SELECT
      c.supplier_id,
      c.source_id,
      CASE
        WHEN c.pre_outcome = 'skipped_identical' THEN 'skipped_identical'
        WHEN c.pre_outcome = 'skipped_stale' THEN 'skipped_stale'
        WHEN w.product_id IS NOT NULL AND c.existing_product_id IS NULL THEN 'inserted'
        WHEN w.product_id IS NOT NULL THEN 'updated'
        ELSE 'skipped_stale'
      END AS outcome,
      w.product_id,
      c.source_updated_at AS incoming_source_updated_at,
      c.existing_source_updated_at,
      CASE
        WHEN c.pre_outcome = 'skipped_identical' THEN 'incoming_source_updated_at_equal_to_existing'
        WHEN c.pre_outcome = 'skipped_stale' THEN 'incoming_source_updated_at_older_than_existing'
        WHEN w.product_id IS NULL AND c.pre_outcome = 'write' THEN 'concurrent_newer_row_in_database'
        ELSE NULL
      END AS skip_reason
    FROM classified AS c
    LEFT JOIN written AS w
      ON w.supplier_id = c.supplier_id AND w.source_id = c.source_id
  ),
  summary AS (
    SELECT
      count(*)::int AS attempted,
      count(*) FILTER (WHERE outcome = 'inserted')::int AS inserted,
      count(*) FILTER (WHERE outcome = 'updated')::int AS updated,
      count(*) FILTER (WHERE outcome = 'skipped_stale')::int AS skipped_stale,
      count(*) FILTER (WHERE outcome = 'skipped_identical')::int AS skipped_identical
    FROM item_rows
  )
  SELECT jsonb_build_object(
    'summary',
    (SELECT to_jsonb(summary) FROM summary),
    'items',
    COALESCE(
      (
        SELECT jsonb_agg(
          jsonb_build_object(
            'supplier_id', ir.supplier_id,
            'source_id', ir.source_id,
            'outcome', ir.outcome,
            'product_id', ir.product_id,
            'incoming_source_updated_at', ir.incoming_source_updated_at,
            'existing_source_updated_at', ir.existing_source_updated_at,
            'skip_reason', ir.skip_reason
          )
          ORDER BY ir.source_id
        )
        FROM item_rows AS ir
      ),
      '[]'::jsonb
    )
  )
  INTO v_result;

  RETURN v_result;
END;
$$;