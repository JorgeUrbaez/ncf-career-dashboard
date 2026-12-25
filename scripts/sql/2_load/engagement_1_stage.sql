-- =====================================================================
-- Symplicity counseling load, step 1 of 2: create the empty staging table.
-- First get the file:
--   .venv\Scripts\python scripts\python\symplicity_pull_counseling_report.py
-- (report "Counseling Appointments (All)" -> data\symplicity\counseling_report.csv).
-- Then import that CSV into career_center.stg_counseling
-- (DBeaver: right-click the table > Import Data > CSV; map columns by POSITION,
-- the CSV headers differ from these names; leave "empty string as NULL" on),
-- then run engagement_2_load.sql.
-- Staging holds names and emails (FERPA).
-- =====================================================================
SET search_path TO career_center;

DROP TABLE IF EXISTS stg_counseling;
CREATE TABLE stg_counseling (
    student_name          text,   -- Name
    student_email         text,   -- Email
    counseling_type       text,   -- label with length, e.g. 'Mock Interview Practice (50 mins)'; may end '(archived)'
    meeting_format        text,   -- In-Person | Virtual
    appointment_length    text,
    counseling_date       text,   -- Aug 19, 2026
    counseling_time       text,   -- 1:00 PM, or -
    counselor             text,   -- 'Alex Example', 'Jordan Sample (Fellowships/Scholarships Advisor)'
    appointment_cancelled text,   -- Yes | No
    walk_in               text,   -- Yes | No
    kiosk_check_in_time   text,   -- Aug 19, 2026, 12:52 PM, or -
    student_id            text,   -- N-number
    career_counseling_id  text,   -- = API record id; becomes source_record_id
    approved              text,
    last_modified         text
);
