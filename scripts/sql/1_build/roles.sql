-- =====================================================================
-- Read-only role for R / analysis. No access to dim_student (N-numbers,
-- names, email); it reads v_student and every other table instead.
-- Run as the admin user AFTER tables_creation.sql. Safe to re-run
-- (re-run it after adding new tables so they get the grant too).
--
-- The password is NOT in this file. After the first run, set it by hand:
--   ALTER ROLE analyst PASSWORD '<choose one>';
-- then put it in .env (never in code or git).
-- =====================================================================
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'analyst') THEN
    CREATE ROLE analyst LOGIN;
  END IF;
END $$;

GRANT USAGE ON SCHEMA career_center TO analyst;

REVOKE ALL ON ALL TABLES IN SCHEMA career_center FROM analyst;

DO $$
DECLARE r record;
BEGIN
  FOR r IN
    SELECT c.relname
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'career_center'
      AND c.relkind IN ('r', 'v')
      AND c.relname NOT IN ('dim_student', 'app_user', 'update_log')  -- identities, password hashes
      AND c.relname NOT LIKE 'stg\_%'     -- staging tables hold N-numbers / names
  LOOP
    EXECUTE format('GRANT SELECT ON career_center.%I TO analyst', r.relname);
  END LOOP;
END $$;
