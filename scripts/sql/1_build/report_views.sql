-- =====================================================================
-- Annual Report views. Run after tables_creation.sql; safe to re-run.
-- Pattern for every metric: a period, then total and unduplicated.
--   total        = COUNT(*)
--   unduplicated = COUNT(DISTINCT student_id)  (within the period shown)
-- Cancelled appointments are kept in the table but not counted here.
-- Academic year / term are derived from the dates at report time later.
-- =====================================================================
SET search_path TO career_center;

-- All engagement types together, per month
CREATE OR REPLACE VIEW v_engagement_by_month AS
SELECT date_trunc('month', e.event_date)::date AS month_start,
       count(*)                     AS total,
       count(DISTINCT e.student_id) AS unduplicated
FROM fact_engagement e
WHERE NOT e.cancelled
GROUP BY 1;

-- Per month and event category (a student in two categories counts in each)
CREATE OR REPLACE VIEW v_engagement_by_month_type AS
SELECT date_trunc('month', e.event_date)::date AS month_start,
       t.category,
       count(*)                     AS total,
       count(DISTINCT e.student_id) AS unduplicated
FROM fact_engagement e
JOIN dim_eventtype t USING (event_type_id)
WHERE NOT e.cancelled
GROUP BY 1, 2;
