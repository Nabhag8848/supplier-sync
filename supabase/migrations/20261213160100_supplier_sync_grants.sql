-- PostgREST / service_role access to catalog tables (workers use secret key).

GRANT USAGE ON SCHEMA supplier_sync TO postgres, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA supplier_sync TO postgres, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA supplier_sync
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO postgres, service_role;