-- =====================================================================
-- Student load, step 1 of 2: create the empty staging table.
-- First run scripts\python\prep_symplicity_students.py. Then import symplicity_students_clean.csv into career_center.stg_student
-- (DBeaver: right-click the table > Import Data > CSV; map columns by name),
-- then run students_2_load.sql.
-- =====================================================================
SET search_path TO career_center;

DROP TABLE IF EXISTS stg_student;
CREATE TABLE stg_student (
    symplicity_id   text,
    n_number        text,
    first_name      text,
    last_name       text,
    student_email   text,
    major_name      text,
    class_level     text,
    degree_level    text,
    status          text,
    is_alumnus      text,
    graduation_date text,
    gender          text
);



