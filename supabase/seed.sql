-- Local/dev seed data (applied on `supabase db reset` when [db.seed] is enabled).
-- Suppliers are product manufacturers/brands (e.g. Logitech, Samsung), not retail
-- marketplaces or e-commerce platforms. Stable UUIDs below are for docs and fixtures;
-- products are not seeded here.

INSERT INTO supplier_sync.suppliers (id, name)
VALUES
  ('c9a0e840-0e29-41d4-a716-446655440001', 'Logitech'),
  ('c9a0e840-0e29-41d4-a716-446655440002', 'Samsung'),
  ('c9a0e840-0e29-41d4-a716-446655440003', 'Nike'),
  ('c9a0e840-0e29-41d4-a716-446655440004', 'Philips'),
  ('c9a0e840-0e29-41d4-a716-446655440005', 'Sony'),
  ('c9a0e840-0e29-41d4-a716-446655440006', 'Levi''s'),
  ('c9a0e840-0e29-41d4-a716-446655440007', 'IKEA'),
  ('c9a0e840-0e29-41d4-a716-446655440008', 'Bosch'),
  ('c9a0e840-0e29-41d4-a716-446655440009', 'Dell'),
  ('c9a0e840-0e29-41d4-a716-44665544000a', 'Unilever'),
  ('c9a0e840-0e29-41d4-a716-44665544000b', 'Brother'),
  ('c9a0e840-0e29-41d4-a716-44665544000c', 'Dyson')
ON CONFLICT (name) DO NOTHING;