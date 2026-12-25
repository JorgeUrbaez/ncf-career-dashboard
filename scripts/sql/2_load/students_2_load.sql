-- =====================================================================
-- Student load, step 2 of 2: move stg_student into dim_major / dim_student.
-- stg_student is NOT dropped here (it holds N-numbers); drop it yourself
-- when done: DROP TABLE career_center.stg_student;
-- Run AFTER importing symplicity_students_clean.csv into career_center.stg_student.
-- Safe to re-run: existing majors and students (by email) are skipped.
-- =====================================================================
SET search_path TO career_center;

-- 0) Staging must be loaded
DO $$
BEGIN
  IF (SELECT count(*) FROM stg_student) = 0 THEN
    RAISE EXCEPTION 'stg_student is empty - import symplicity_students_clean.csv first';
  END IF;
END $$;

-- 1) New majors (matched case-insensitively, so 'Liberal Arts' = existing 'Liberal arts')
INSERT INTO dim_major (major_name)
SELECT DISTINCT ON (lower(trim(s.major_name))) trim(s.major_name)
FROM stg_student s
WHERE trim(s.major_name) <> ''
  AND NOT EXISTS (SELECT 1 FROM dim_major m
                  WHERE lower(m.major_name) = lower(trim(s.major_name)))
ORDER BY lower(trim(s.major_name)), trim(s.major_name);

-- 2) Students. Blank major -> default major 1 (Liberal arts).
INSERT INTO dim_student
  (symplicity_id, n_number, first_name, last_name, student_email, major_id,
   class_level, degree_level, status, is_alumnus, graduation_date, gender)
SELECT s.symplicity_id, s.n_number, s.first_name, s.last_name, s.student_email,
       COALESCE(m.major_id, 1),
       s.class_level, s.degree_level, s.status,
       s.is_alumnus::boolean,
       NULLIF(s.graduation_date, '')::date,
       NULLIF(s.gender, '')
FROM stg_student s
LEFT JOIN dim_major m ON lower(m.major_name) = lower(trim(s.major_name))
WHERE NOT EXISTS (SELECT 1 FROM dim_student d
                  WHERE lower(d.student_email) = lower(s.student_email));

-- 3) Checks
SELECT (SELECT count(*) FROM stg_student)                         AS staged,
       (SELECT count(*) FROM dim_student)                         AS students,
       (SELECT count(*) FROM dim_student WHERE is_alumnus)        AS alumni,
       (SELECT count(*) FROM dim_major)                           AS majors;

SELECT m.major_name, count(*) AS students
FROM dim_student d JOIN dim_major m USING (major_id)
GROUP BY m.major_name ORDER BY students DESC LIMIT 10;
