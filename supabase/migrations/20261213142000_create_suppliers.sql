-- Suppliers catalog; each product belongs to one supplier.
-- Assessment natural key (organisation + supplier + external id) still pending organisation_id.

CREATE TABLE supplier_sync.suppliers (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  CONSTRAINT suppliers_name_unique UNIQUE (name)
);

ALTER TABLE supplier_sync.products
  ADD COLUMN supplier_id uuid NOT NULL REFERENCES supplier_sync.suppliers (id);

CREATE INDEX products_supplier_id_idx ON supplier_sync.products (supplier_id);