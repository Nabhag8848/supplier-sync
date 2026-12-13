-- Products catalog (single-supplier prototype).
-- Dedicated schema: PostgreSQL identifier `supplier_sync` (UI / product name: supplier-sync).
-- Natural key for upserts (assessment): organisation + supplier + external product id.
-- organisation_id and UNIQUE(organisation_id, supplier_id, source_id) in a follow-up migration;
-- source_id alone is NOT unique (same external id can exist per supplier/org).

CREATE SCHEMA IF NOT EXISTS supplier_sync;

CREATE TYPE supplier_sync.product_category AS ENUM (
  'electronics',
  'clothing',
  'home_and_garden',
  'sports_and_outdoors',
  'books_and_media',
  'health_and_beauty',
  'toys_and_games',
  'food_and_grocery',
  'other'
);

CREATE TYPE supplier_sync.product_availability AS ENUM (
  'in_stock',
  'out_of_stock',
  'available'
);

CREATE TABLE supplier_sync.products (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  source_id text NOT NULL,
  name text NOT NULL,
  category supplier_sync.product_category NOT NULL,
  price numeric(12, 2) NOT NULL,
  availability supplier_sync.product_availability NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  source_created_at timestamptz,
  source_updated_at timestamptz,
  last_updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT products_price_non_negative CHECK (price >= 0)
);

CREATE OR REPLACE FUNCTION supplier_sync.set_products_last_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  NEW.last_updated_at = now();
  RETURN NEW;
END;
$$;

CREATE TRIGGER products_set_last_updated_at
  BEFORE UPDATE ON supplier_sync.products
  FOR EACH ROW
  EXECUTE FUNCTION supplier_sync.set_products_last_updated_at();