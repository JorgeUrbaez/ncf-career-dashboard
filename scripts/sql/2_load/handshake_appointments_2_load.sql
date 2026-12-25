-- =====================================================================
-- Handshake appointments load, step 2 of 2: stg_hs_appt -> dim_student
-- (past students), fact_engagement. Run in ONE go (Alt+X)
-- AFTER importing handshake_appointments_clean_mapped.csv into
-- career_center.stg_hs_appt.
-- RELOAD WITH NEW EVENT TYPES: appointments already loaded are skipped, so
-- first run the commented-out block "0b" below by hand (it deletes the
-- Handshake engagements and the unused old event types).
-- Safe to re-run: a Handshake appointment already loaded is skipped
-- (unique on source_system + source_record_id).
-- Students are matched on email. An email not in dim_student is a past
-- student: added as alumnus, n_number NULL, class level / degree level
-- from their most recent appointment. Existing students only get their
-- handshake_id filled in.
-- Appointment type: stg_hs_appt.symplicity_type (already mapped to the Symplicity
-- type names by map_handshake_types.py) is inserted into dim_eventtype and joined
-- on dim_eventtype.subtype. A blank type is '(no type in Symplicity)'.
-- Staff: matched on name without the "(Last Names ...)" part; staff who
-- are not in dim_staff (most past staff) keep staff_id NULL and are listed.
-- Rows without a usable date are rejected and listed (never dropped silently).
-- Staging is NOT dropped here, so you can read every result below first;
-- run the DROP TABLE at the very bottom by hand when done.
-- =====================================================================
SET search_path TO career_center;

-- 0) Prerequisites
DO $$
BEGIN
  IF (SELECT count(*) FROM stg_hs_appt) = 0 THEN
    RAISE EXCEPTION 'stg_hs_appt is empty - import handshake_appointments_clean.csv first';
  END IF;
  IF EXISTS (SELECT 1 FROM stg_hs_appt WHERE symplicity_type IS NULL OR symplicity_type = '') THEN
    RAISE EXCEPTION 'stg_hs_appt.symplicity_type has empty values - import the _mapped.csv';
  END IF;
END $$;

-- 0b) ONE-TIME CLEANUP before reloading with the new types. Run by hand,
--     only if fact_engagement still holds the first load (57 old types):
-- DELETE FROM fact_engagement WHERE source_system = 'handshake';
-- DELETE FROM dim_eventtype et
--  WHERE NOT EXISTS (SELECT 1 FROM fact_engagement f WHERE f.event_type_id = et.event_type_id)
--    AND NOT EXISTS (SELECT 1 FROM dim_event e WHERE e.event_type_id = et.event_type_id);

-- 0c) Event types: one row per Symplicity type name found in staging.
INSERT INTO dim_eventtype (subtype, category)
SELECT DISTINCT symplicity_type, 'Counseling'
FROM stg_hs_appt
ON CONFLICT (subtype) DO NOTHING;

-- The CSV import may bring empty cells in as '' instead of NULL.
UPDATE stg_hs_appt
SET appt_when       = NULLIF(trim(appt_when), ''),
    checked_in      = NULLIF(trim(checked_in), ''),
    walk_in         = NULLIF(trim(walk_in), ''),
    graduation_date = NULLIF(trim(graduation_date), '');

-- 1a) Existing students: remember their Handshake id (never reuse an id).
UPDATE dim_student d
SET handshake_id = s.hid
FROM (SELECT DISTINCT ON (lower(trim(student_email)))
             lower(trim(student_email)) AS email, handshake_student_id AS hid
      FROM stg_hs_appt
      WHERE handshake_student_id IS NOT NULL
      ORDER BY lower(trim(student_email)), appt_when DESC NULLS LAST) s
WHERE lower(d.student_email) = s.email
  AND d.handshake_id IS NULL
  AND NOT EXISTS (SELECT 1 FROM dim_student o WHERE o.handshake_id = s.hid);

-- 1b) Past students: every email not in dim_student becomes an alumnus.
INSERT INTO dim_student
  (n_number, first_name, last_name, student_email, handshake_id,
   class_level, degree_level, status, is_alumnus, graduation_date)
SELECT NULL,
       COALESCE(NULLIF(split_part(trim(student_name), ' ', 1), ''), 'Unknown'),
       COALESCE(NULLIF(trim(substr(trim(student_name),
                                   length(split_part(trim(student_name), ' ', 1)) + 1)), ''), 'Unknown'),
       email,
       hid,
       COALESCE(NULLIF(school_year, ''), 'Unknown'),
       COALESCE(NULLIF(education_level, ''), 'Unknown'),
       'Unknown',
       true,
       NULLIF(graduation_date, '')::date
FROM (SELECT DISTINCT ON (lower(trim(student_email)))
             lower(trim(student_email)) AS email,
             student_name, school_year, education_level, graduation_date,
             handshake_student_id AS hid
      FROM stg_hs_appt
      WHERE trim(student_email) <> ''
      ORDER BY lower(trim(student_email)), appt_when DESC NULLS LAST) s
WHERE NOT EXISTS (SELECT 1 FROM dim_student d WHERE lower(d.student_email) = s.email)
ON CONFLICT DO NOTHING;

-- 2) Appointments
WITH matched AS (
  SELECT d.student_id,
         et.event_type_id,
         st.staff_id,
         s.appt_when::timestamp::date                      AS event_date,
         s.appt_when::timestamp::time                      AS event_time,
         trim(s.status)                                    AS status,
         s.checked_in::boolean                             AS checked_in,
         trim(s.status) = 'cancelled'                      AS cancelled,
         COALESCE(s.walk_in::boolean, false)               AS walk_in,
         NULLIF(trim(s.meeting_format), '')                AS meeting_format,
         s.appointment_id
  FROM stg_hs_appt s
  JOIN dim_student d ON lower(d.student_email) = lower(trim(s.student_email))
  JOIN dim_eventtype et ON et.subtype = s.symplicity_type
  LEFT JOIN dim_staff st
       ON lower(st.first_name || ' ' || st.last_name)
        = lower(trim(regexp_replace(s.staff, '\s*\(.*\)\s*$', '')))
  WHERE s.appt_when IS NOT NULL
),
ins AS (
  INSERT INTO fact_engagement
    (student_id, event_type_id, staff_id, event_date, event_time, status,
     checked_in, cancelled, walk_in, meeting_format, source_system, source_record_id)
  SELECT student_id, event_type_id, staff_id, event_date, event_time, status,
         checked_in, cancelled, walk_in, meeting_format, 'handshake', appointment_id
  FROM matched
  ON CONFLICT DO NOTHING
  RETURNING 1
)
SELECT (SELECT count(*) FROM stg_hs_appt)                          AS staged,
       (SELECT count(*) FROM matched)                              AS with_date_and_student,
       (SELECT count(*) FROM ins)                                  AS newly_loaded,
       (SELECT count(*) FROM stg_hs_appt WHERE appt_when IS NULL)  AS rejected_no_date,
       (SELECT count(*) FROM dim_student WHERE n_number IS NULL)   AS students_without_n_number;
-- with_date_and_student - newly_loaded = rows skipped (already loaded earlier)

-- 3) Skipped: staged appointments that are still not in fact_engagement
SELECT s.appointment_id, s.appt_when, s.appointment_type, s.source_sheet
FROM stg_hs_appt s
WHERE s.appt_when IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM fact_engagement f
                  WHERE f.source_system = 'handshake'
                    AND f.source_record_id = s.appointment_id)
ORDER BY s.appt_when;

-- 4) Rejected: no usable date
SELECT appointment_id, appt_when, appointment_type, source_sheet
FROM stg_hs_appt WHERE appt_when IS NULL ORDER BY appointment_id;

-- 5) Staff not matched to dim_staff (staff_id left empty for them)
SELECT trim(staff) AS unmatched_staff, count(*) AS rows
FROM stg_hs_appt s
WHERE NOT EXISTS (SELECT 1 FROM dim_staff st
                  WHERE lower(st.first_name || ' ' || st.last_name)
                      = lower(trim(regexp_replace(s.staff, '\s*\(.*\)\s*$', ''))))
GROUP BY 1 ORDER BY 2 DESC;

-- 6) Raw appointment type -> consolidated type (check the grouping)
SELECT symplicity_type                       AS event_type,
       trim(appointment_type)                AS raw_type,
       count(*)                              AS rows
FROM stg_hs_appt GROUP BY 1, 2 ORDER BY 1, 3 DESC;

-- 7) When everything looks right, remove staging by hand
--    (it holds student names and emails):
-- DROP TABLE stg_hs_appt;
