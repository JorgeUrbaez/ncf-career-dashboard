-- =====================================================================
-- Handshake appointments load, step 1 of 2: create the empty staging table.
-- First run scripts\python\prep_handshake_appointments.py: it turns the 8-sheet xlsx
-- (whose column layout changes by year) into data\clean\handshake_appointments_clean.csv.
-- Then run scripts\python\map_handshake_types.py: it adds symplicity_type and writes
-- data\clean\handshake_appointments_clean_mapped.csv.
-- Then import THAT CSV into career_center.stg_hs_appt
-- (DBeaver: right-click the table > Import Data > CSV; map columns by name,
-- leave the "empty string as NULL" option on), then run
-- handshake_appointments_2_load.sql.
-- Staging holds names and emails (FERPA): the load script drops it.
-- =====================================================================
SET search_path TO career_center;

DROP TABLE IF EXISTS stg_hs_appt;
CREATE TABLE stg_hs_appt (
    appointment_id       text,
    handshake_student_id text,
    student_email        text,
    student_name         text,
    staff                text,
    appointment_type     text,
    symplicity_type      text,  
    appt_when            text,     -- 2019-03-05 14:30:00
    status               text,     -- completed | cancelled | no_show | approved | started
    checked_in           text,     -- true | false
    meeting_format       text,
    walk_in              text,     -- true | false
    school_year          text,
    education_level      text,
    graduation_date      text,
    source_sheet         text
);
