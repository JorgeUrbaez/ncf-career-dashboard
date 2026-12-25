SET search_path TO career_center;
/* Data quality checks (questions 1-14). Run one query at a time. */

/* 0. exact source_system values (use these spellings below) */
SELECT DISTINCT source_system FROM career_center.fact_engagement;

/* ---------- A. Coverage and gaps ---------- */

/* 1. months with no non-cancelled rows between first and last event_date */
WITH bounds AS (
  SELECT date_trunc('month', MIN(event_date))::date AS first_month,
         date_trunc('month', MAX(event_date))::date AS last_month
  FROM career_center.fact_engagement
),
all_months AS (
  SELECT generate_series(first_month, last_month, interval '1 month')::date AS month
  FROM bounds
),
monthly AS (
  SELECT date_trunc('month', event_date)::date AS month, COUNT(*) AS n_appointments
  FROM career_center.fact_engagement
  WHERE NOT cancelled
  GROUP BY date_trunc('month', event_date)
)
SELECT am.month
FROM all_months am
LEFT JOIN monthly m ON m.month = am.month
WHERE m.month IS NULL
ORDER BY am.month;

/* 2. non-cancelled appointments and unduplicated students per source per year */
SELECT
  source_system,
  EXTRACT(YEAR FROM event_date)::int AS year,
  COUNT(*) AS n_appointments,
  COUNT(DISTINCT student_id) AS n_students
FROM career_center.fact_engagement
WHERE NOT cancelled
GROUP BY source_system, EXTRACT(YEAR FROM event_date)
ORDER BY source_system, EXTRACT(YEAR FROM event_date);

/* 3. system overlap check */
SELECT
  source_system,
  MIN(event_date) AS first_event_date,
  MAX(event_date) AS last_event_date,
  COUNT(*) FILTER (WHERE event_date::date >= DATE '2025-08-01') AS n_on_or_after_aug1,
  COUNT(*) FILTER (WHERE event_date::date <  DATE '2025-08-01') AS n_before_aug1
FROM career_center.fact_engagement
WHERE NOT cancelled
GROUP BY source_system
ORDER BY source_system;

/* 4. odd dates */
SELECT
  source_system,
  COUNT(*) FILTER (WHERE event_date IS NULL)                   AS n_null,
  COUNT(*) FILTER (WHERE event_date::date > CURRENT_DATE)      AS n_future,
  COUNT(*) FILTER (WHERE event_date::date < DATE '2018-01-01') AS n_before_2018,
  COUNT(*)                                                     AS n_total
FROM career_center.fact_engagement
GROUP BY source_system
ORDER BY source_system;

/* ---------- B. Duplicates ---------- */

/* 5. same appointment twice, split by source (case-insensitive match on the name) */
SELECT student_id, event_type_id, event_date, event_time, COUNT(*) AS n_rows
FROM career_center.fact_engagement
WHERE NOT cancelled
  AND lower(source_system) = 'handshake'
GROUP BY student_id, event_type_id, event_date, event_time
HAVING COUNT(*) > 1
ORDER BY n_rows DESC;

SELECT student_id, event_type_id, event_date, event_time, COUNT(*) AS n_rows
FROM career_center.fact_engagement
WHERE NOT cancelled
  AND lower(source_system) = 'symplicity'
GROUP BY student_id, event_type_id, event_date, event_time
HAVING COUNT(*) > 1
ORDER BY n_rows DESC;

/* 6. duplicate source ids (cancelled rows included, NULL ids excluded) */
SELECT source_system, source_record_id, COUNT(*) AS n_rows
FROM career_center.fact_engagement
WHERE source_record_id IS NOT NULL
GROUP BY source_system, source_record_id
HAVING COUNT(*) > 1
ORDER BY n_rows DESC;

/* 6b. how many rows have no source id, per source */
SELECT source_system, COUNT(*) AS n_null_source_id
FROM career_center.fact_engagement
WHERE source_record_id IS NULL
GROUP BY source_system;

/* 7a. duplicate emails, case-insensitive */
SELECT lower(student_email) AS email_lower, COUNT(*) AS n_rows
FROM career_center.dim_student
GROUP BY lower(student_email)
HAVING COUNT(*) > 1
ORDER BY n_rows DESC;

/* 7b. duplicate N-numbers */
SELECT n_number, COUNT(*) AS n_rows
FROM career_center.dim_student
WHERE n_number IS NOT NULL
GROUP BY n_number
HAVING COUNT(*) > 1
ORDER BY n_rows DESC;

/* ---------- C. Missing or broken links ---------- */

/* 8. orphans (LEFT JOIN also catches NULL ids) */
SELECT
  COUNT(*) FILTER (WHERE ds.student_id IS NULL)                         AS n_orphan_student,
  COUNT(*) FILTER (WHERE et.event_type_id IS NULL)                      AS n_orphan_event_type,
  COUNT(*) FILTER (WHERE ds.student_id IS NULL OR et.event_type_id IS NULL) AS n_orphan_either
FROM career_center.fact_engagement fe
LEFT JOIN career_center.dim_student   ds ON ds.student_id    = fe.student_id
LEFT JOIN career_center.dim_eventtype et ON et.event_type_id = fe.event_type_id;

/* 9. event types no engagement row uses */
SELECT et.*
FROM career_center.dim_eventtype et
WHERE NOT EXISTS (
  SELECT 1
  FROM career_center.fact_engagement fe
  WHERE fe.event_type_id = et.event_type_id
);

/* 10. students without engagement, by alumni flag */
WITH engaged AS (
  SELECT DISTINCT student_id FROM career_center.fact_engagement
)
SELECT ds.is_alumnus, COUNT(*) AS n_students
FROM career_center.dim_student ds
LEFT JOIN engaged e ON e.student_id = ds.student_id
WHERE e.student_id IS NULL
GROUP BY ds.is_alumnus;

/* 11. students with NULL n_number, and how many have only Handshake rows */
WITH src AS (
  SELECT student_id, BOOL_AND(lower(source_system) = 'handshake') AS only_handshake
  FROM career_center.fact_engagement
  GROUP BY student_id
)
SELECT
  COUNT(*)                                 AS n_null_n_number,
  COUNT(*) FILTER (WHERE s.only_handshake) AS n_handshake_only
FROM career_center.dim_student ds
LEFT JOIN src s ON s.student_id = ds.student_id
WHERE ds.n_number IS NULL;

/* 12. staff link: rows with no staff recorded vs rows pointing to a missing staff row */
SELECT
  COUNT(*) FILTER (WHERE fe.staff_id IS NULL)                            AS n_no_staff_recorded,
  COUNT(*) FILTER (WHERE fe.staff_id IS NOT NULL AND st.staff_id IS NULL) AS n_broken_staff_link
FROM career_center.fact_engagement fe
LEFT JOIN career_center.dim_staff st ON st.staff_id = fe.staff_id;

/* ---------- D. Value checks ---------- */

/* 13. cancelled and walk-in share, per source and year */
SELECT
  source_system,
  EXTRACT(YEAR FROM event_date)::int AS year,
  COUNT(*) AS n_rows,
  COUNT(*) FILTER (WHERE cancelled) AS n_cancelled,
  ROUND(100.0 * COUNT(*) FILTER (WHERE cancelled) / COUNT(*), 1) AS pct_cancelled,
  COUNT(*) FILTER (WHERE walk_in) AS n_walk_in,
  ROUND(100.0 * COUNT(*) FILTER (WHERE walk_in) / COUNT(*), 1) AS pct_walk_in
FROM career_center.fact_engagement
GROUP BY source_system, EXTRACT(YEAR FROM event_date)
ORDER BY source_system, EXTRACT(YEAR FROM event_date);

/* 14. missing times, with share of each source */
SELECT
  source_system,
  COUNT(*) FILTER (WHERE event_time IS NULL) AS n_null_time,
  COUNT(*) AS n_total,
  ROUND(100.0 * COUNT(*) FILTER (WHERE event_time IS NULL) / COUNT(*), 1) AS pct_null_time
FROM career_center.fact_engagement
GROUP BY source_system
ORDER BY source_system;
