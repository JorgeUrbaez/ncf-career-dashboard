-- =====================================================================
-- Symplicity counseling load, step 2 of 2: stg_counseling -> fact_engagement.
-- Run in ONE go (Alt+X) AFTER importing counseling_report.csv into stg_counseling.
-- Safe to re-run: keyed on source_system 'symplicity' + Career Counseling ID.
-- A re-run UPDATES rows that changed (e.g. an appointment cancelled later).
--
-- Rules
--  * Students match on email. No match -> NOT loaded, listed in section 4.
--  * Type: strip '(N mins)' and '(archived)' from the label; archived/old labels go
--    to the consolidated types in type_map below (PROPOSED, same choices as
--    map_handshake_types.py; Jorge confirms). Blank type -> '(no type in Symplicity)'.
--    An archived type missing from type_map stops the script.
--  * Cancelled rows are loaded and kept (cancelled = true); counts exclude them.
--  * checked_in = a kiosk check-in time exists. Counting rule is unchanged:
--    every non-cancelled Symplicity row counts.
--  * Staff: first initial + last name (Alex = Alexandra). Archived staff and
--    'Test Manager' keep staff_id NULL (listed in section 5).
--  * Staging is NOT dropped here; drop it by hand at the bottom when done.
-- =====================================================================
SET search_path TO career_center;

DO $$
BEGIN
  IF (SELECT count(*) FROM stg_counseling) = 0 THEN
    RAISE EXCEPTION 'stg_counseling is empty - import counseling_report.csv first';
  END IF;
END $$;

-- The CSV import may bring empty cells in as ''; '-' also means empty.
UPDATE stg_counseling SET
  counseling_type     = NULLIF(trim(counseling_type), ''),
  counselor           = NULLIF(trim(counselor), ''),
  counseling_time     = NULLIF(NULLIF(trim(counseling_time), ''), '-'),
  kiosk_check_in_time = NULLIF(NULLIF(trim(kiosk_check_in_time), ''), '-');

-- 0) Old/archived labels -> consolidated type (PROPOSED)
DROP TABLE IF EXISTS pg_temp.type_map, pg_temp.stg_typed, pg_temp.staff_match;
CREATE TEMP TABLE type_map (old_type text PRIMARY KEY, new_type text NOT NULL);
INSERT INTO type_map VALUES
 ('Global Education/Study Abroad/National Student Exchange Application Strategy & Review', 'Explore & Apply: International Education/Study Abroad/National Student Exchange'),
 ('Fellowships & Scholarships Application Strategy & Review', 'Explore & Apply: Fellowships & Scholarships'),
 ('Mock Interview for Fellowships or Scholarships', 'Explore & Apply: Fellowships & Scholarships'),
 ('Prepare for Thesis: Get Started & Develop a Plan', 'Prepare for Thesis & Bacc Exam Practice'),
 ('Prepare for Thesis: Accountability Check-In', 'Prepare for Thesis & Bacc Exam Practice'),
 ('Explore Pre-Health Careers', 'Pre-Health Career Planning & Strategies for Success'),
 ('Personal Statement Writing (Graduate & Professional School)', 'Post-Grad Planning'),
 ('Explore Graduate/Professional School', 'Post-Grad Planning'),
 ('Prepare Your Strategic Career Plan', 'Develop Your Job and/or Internship Search Strategy'),
 ('Cover Letter Writing for Beginners', 'Professional Document Writing for Beginners');

CREATE TEMP TABLE stg_typed AS
SELECT s.*,
       base.t AS base_label,
       COALESCE(m.new_type, base.t, '(no type in Symplicity)') AS event_type
FROM stg_counseling s
CROSS JOIN LATERAL (
  SELECT NULLIF(trim(regexp_replace(regexp_replace(s.counseling_type,
           '\s*\(archived\)\s*$', ''), '\s*\(\d+ mins\)\s*$', '')), '') AS t) base
LEFT JOIN type_map m ON m.old_type = base.t;

DO $$
DECLARE bad text;
BEGIN
  SELECT string_agg(DISTINCT counseling_type, E'\n') INTO bad
  FROM stg_typed t
  WHERE t.counseling_type ~ '\(archived\)'
    AND NOT EXISTS (SELECT 1 FROM type_map m WHERE m.old_type = t.base_label);
  IF bad IS NOT NULL THEN
    RAISE EXCEPTION E'Archived types not in type_map:\n%', bad;
  END IF;
END $$;

-- 1) Event types
INSERT INTO dim_eventtype (subtype, category)
SELECT DISTINCT event_type, 'Counseling' FROM stg_typed
ON CONFLICT (subtype) DO NOTHING;

-- 2) Staff match: initial + last name (spaces removed); the dim name may be longer
--    (a two-part surname written as one word). One staff row per counselor text.
CREATE TEMP TABLE staff_match AS
SELECT DISTINCT ON (c.counselor) c.counselor, st.staff_id
FROM (
  SELECT counselor,
         lower(left(nm, 1) || replace(substr(nm, position(' ' in nm) + 1), ' ', '')) AS k
  FROM (SELECT DISTINCT counselor,
               regexp_replace(trim(counselor), '\s*\(.*\)\s*$', '') AS nm
        FROM stg_counseling WHERE counselor IS NOT NULL) x
) c
JOIN dim_staff st
  ON lower(left(st.first_name, 1) || replace(st.last_name, ' ', '')) LIKE c.k || '%'
ORDER BY c.counselor, st.staff_id;

-- 3) Load
WITH matched AS (
  SELECT d.student_id, et.event_type_id, sm.staff_id,
         to_date(s.counseling_date, 'Mon DD, YYYY')                          AS event_date,
         CASE WHEN s.counseling_time IS NOT NULL
              THEN to_timestamp(s.counseling_time, 'HH12:MI AM')::time END   AS event_time,
         CASE WHEN s.kiosk_check_in_time IS NOT NULL
              THEN to_timestamp(s.kiosk_check_in_time, 'Mon DD, YYYY, HH12:MI AM')::time END AS kiosk_time,
         (s.kiosk_check_in_time IS NOT NULL)                                 AS checked_in,
         (trim(s.appointment_cancelled) = 'Yes')                             AS cancelled,
         (trim(s.walk_in) = 'Yes')                                           AS walk_in,
         lower(replace(trim(s.meeting_format), '-', ' '))                    AS meeting_format,
         CASE WHEN trim(s.appointment_cancelled) = 'Yes' THEN 'Cancelled'
              ELSE COALESCE(NULLIF(trim(s.approved), ''), 'Approved') END    AS status,
         trim(s.career_counseling_id)                                        AS rec_id
  FROM stg_typed s
  JOIN dim_student d    ON lower(d.student_email) = lower(trim(s.student_email))
  JOIN dim_eventtype et ON et.subtype = s.event_type
  LEFT JOIN staff_match sm ON sm.counselor = s.counselor
  WHERE s.counseling_date IS NOT NULL AND trim(s.career_counseling_id) <> ''
),
ins AS (
  INSERT INTO fact_engagement
    (student_id, event_type_id, staff_id, event_date, event_time, kiosk_check_in_time,
     status, checked_in, cancelled, walk_in, meeting_format, source_system, source_record_id)
  SELECT student_id, event_type_id, staff_id, event_date, event_time, kiosk_time,
         status, checked_in, cancelled, walk_in, meeting_format, 'symplicity', rec_id
  FROM matched
  ON CONFLICT (source_system, source_record_id) DO UPDATE
    SET student_id = EXCLUDED.student_id, event_type_id = EXCLUDED.event_type_id,
        staff_id = EXCLUDED.staff_id, event_date = EXCLUDED.event_date,
        event_time = EXCLUDED.event_time, kiosk_check_in_time = EXCLUDED.kiosk_check_in_time,
        status = EXCLUDED.status, checked_in = EXCLUDED.checked_in,
        cancelled = EXCLUDED.cancelled, walk_in = EXCLUDED.walk_in,
        meeting_format = EXCLUDED.meeting_format
  RETURNING (xmax = 0) AS inserted
)
SELECT (SELECT count(*) FROM stg_counseling)          AS staged,
       (SELECT count(*) FROM matched)                 AS matched_to_student,
       (SELECT count(*) FROM ins WHERE inserted)      AS newly_inserted,
       (SELECT count(*) FROM ins WHERE NOT inserted)  AS updated_existing,
       (SELECT count(*) FROM stg_counseling) - (SELECT count(*) FROM matched) AS not_loaded;

-- 4) REJECTED: no student with this email in dim_student (not loaded)
SELECT s.career_counseling_id, s.counseling_date, s.student_email, s.student_id AS n_number, s.student_name
FROM stg_counseling s
WHERE NOT EXISTS (SELECT 1 FROM dim_student d WHERE lower(d.student_email) = lower(trim(s.student_email)))
ORDER BY to_date(s.counseling_date, 'Mon DD, YYYY');

-- 5) Counselors not matched to dim_staff (staff_id left empty)
SELECT s.counselor, count(*) AS rows
FROM stg_counseling s
LEFT JOIN staff_match sm ON sm.counselor = s.counselor
WHERE s.counselor IS NOT NULL AND sm.staff_id IS NULL
GROUP BY 1 ORDER BY 2 DESC;

-- 6) Check: label -> consolidated type (confirm the grouping)
SELECT event_type, trim(counseling_type) AS raw_label, count(*) AS rows
FROM stg_typed GROUP BY 1, 2 ORDER BY 1, 3 DESC;

-- 7) Check: counts by month, cancelled kept apart
SELECT date_trunc('month', event_date)::date AS month,
       count(*) FILTER (WHERE NOT cancelled) AS appointments,
       count(*) FILTER (WHERE cancelled)     AS cancelled
FROM fact_engagement WHERE source_system = 'symplicity'
GROUP BY 1 ORDER BY 1;

-- 8) When everything looks right, remove staging by hand (names and emails):
-- DROP TABLE stg_counseling;
