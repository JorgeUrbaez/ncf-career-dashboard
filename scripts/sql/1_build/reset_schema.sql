-- =====================================================================
-- DESTRUCTIVE: deletes the whole career_center schema and ALL its data.
-- Use only to rebuild from scratch, then run the scripts in order:
--   tables_creation.sql, table_population.sql, students_1_stage.sql,
--   (import dim_student_clean.csv), students_2_load.sql,
--   report_views.sql, roles.sql
-- The analyst role itself survives (it lives outside the schema); roles.sql
-- restores its grants.
-- =====================================================================
DROP SCHEMA IF EXISTS career_center CASCADE;
