-- =====================================================================
-- career_center schema: table creation (DDL)
-- Center for Engagement and Opportunity (CEO), New College of Florida
--
-- Purpose : Builds every table needed for the CEO Annual Report and the
--           NCF Factbook metrics (Symplicity + Handshake exports -> Postgres).
--           Handshake = history through mid-2025, Symplicity = current. Every
--           fact row records its source_system so the two never collide.
-- Target  : PostgreSQL 13+ (tested on Supabase / DBeaver).
-- Run     : Execute the WHOLE file as a script (DBeaver: Alt+X).
-- Safe to re-run on an empty or already-built schema (IF NOT EXISTS, etc.).
-- To start from scratch, run reset_schema.sql first.
-- Contains: structure only, plus the one reference row the schema needs
--           (major 1 = 'Liberal arts'). Data loads live in
--           table_population.sql.
--
-- Layout  : 11 dimension tables (descriptive), then 9 fact tables (events),
--           plus one view (v_student) that hides the N-number and contact info.
--           Nothing is hidden at the table level for now (demographics live in
--           dim_student); security tables/roles are added before publishing.
--   Total      = COUNT(*)
--   Unduplicated = COUNT(DISTINCT student_id)
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS career_center;
SET search_path TO career_center;


-- ---------------------------------------------------------------------
-- DIMENSION TABLES
-- ---------------------------------------------------------------------

-- One row per academic term (ISP, Spring, Summer, Fall).
CREATE TABLE IF NOT EXISTS dim_term (
    term_id       int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    academic_year text NOT NULL,              -- e.g. '2025-2026'
    semester      text NOT NULL,              -- ISP | Spring | Summer | Fall
    start_date    date NOT NULL,
    end_date      date NOT NULL,
    CONSTRAINT uq_dim_term_year_semester UNIQUE (academic_year, semester),
    CONSTRAINT chk_dim_term_dates        CHECK (end_date > start_date)
);

CREATE TABLE IF NOT EXISTS dim_major (
    major_id   int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    major_name text NOT NULL,
    department text
);

-- Reference row: the default major for students (dim_student.major_id).
-- Idempotent: does nothing if it already exists, and moves the identity
-- counter past the highest id so later inserts never collide.
INSERT INTO dim_major (major_id, major_name)
OVERRIDING SYSTEM VALUE
VALUES (1, 'Liberal arts')
ON CONFLICT (major_id) DO NOTHING;

SELECT setval(pg_get_serial_sequence('dim_major', 'major_id'),
              (SELECT max(major_id) FROM dim_major));

CREATE TABLE IF NOT EXISTS dim_employer (
    employer_id   int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    name          text NOT NULL,
    industry      text,
    employer_size text,
    employer_type text,
    handshake_id  text                         -- Handshake employer ID
    -- primary_contact_id is added below, after dim_contact exists
);

CREATE TABLE IF NOT EXISTS dim_contact (
    contact_id   int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    employer_id  int  NOT NULL REFERENCES dim_employer (employer_id),
    first_name   text NOT NULL,
    last_name    text NOT NULL,
    title        text,
    email        text NOT NULL,
    phone        text,
    handshake_id text                          -- Handshake contact ID
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_dim_employer_handshake_id ON dim_employer (handshake_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_dim_contact_handshake_id  ON dim_contact  (handshake_id);

-- Closes the employer <-> contact circle (each references the other).
ALTER TABLE dim_employer
    ADD COLUMN IF NOT EXISTS primary_contact_id int REFERENCES dim_contact (contact_id);

CREATE TABLE IF NOT EXISTS dim_eventtype (
    event_type_id int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    subtype       text NOT NULL UNIQUE,       -- e.g. 'Resume review'
    category      text NOT NULL               -- e.g. 'Advising'
);

-- One row per event SESSION (workshop, info session, career fair, class
-- presentation). Holds the session-level counts the reports give when there
-- are no per-student rows. Per-student attendance is fact_engagement.session_id;
-- employers registered for a fair are fact_employeractivity.session_id.
CREATE TABLE IF NOT EXISTS dim_event (
    session_id       int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    event_type_id    int  NOT NULL REFERENCES dim_eventtype (event_type_id),
    name             text NOT NULL,
    start_date       date NOT NULL,
    end_date         date,
    host             text,
    location         text,
    invited_count    int,
    registered_count int,
    checked_in_count int,
    source_system    text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id text,
    loaded_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS dim_gradprogram (
    program_id  int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    name        text NOT NULL,
    institution text NOT NULL,
    CONSTRAINT uq_dim_gradprogram_institution UNIQUE (name, institution)
);

CREATE TABLE IF NOT EXISTS dim_mentor (
    mentor_id    int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    first_name   text NOT NULL,
    last_name    text NOT NULL,
    email        text,
    organization text,
    CONSTRAINT uq_dim_mentor_email UNIQUE (email)
);

CREATE TABLE IF NOT EXISTS dim_staff (
    staff_id        int     PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    first_name      text    NOT NULL,
    last_name       text    NOT NULL,
    email           text    NOT NULL,
    staff_type      text    NOT NULL,         -- staff | intern
    employment_type text    NOT NULL,         -- full-time | part-time
    title           text,
    active          boolean NOT NULL,
    CONSTRAINT uq_dim_staff_email UNIQUE (email)
);

CREATE TABLE IF NOT EXISTS dim_award (
    award_id    int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    name        text NOT NULL,
    description text
);

-- One row per student. n_number (the NCF N-number) is FERPA-sensitive:
-- use the v_student view below for analysis so it is never exposed.
CREATE TABLE IF NOT EXISTS dim_student (
    student_id      int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    n_number        text,                     -- NULL for past students known only from Handshake
    first_name      text NOT NULL,
    last_name       text NOT NULL,
    student_email   text NOT NULL,
    symplicity_id   text,                     -- Symplicity user ID; filled when reports carry it
    handshake_id    text,                     -- Handshake student ID (appointment exports carry it)
    major_id        int  NOT NULL DEFAULT 1 REFERENCES dim_major (major_id),  -- 1 = Liberal arts
    class_level     text NOT NULL,
    degree_level    text NOT NULL,
    status          text NOT NULL,
    is_alumnus      boolean NOT NULL,
    graduation_date date,
    -- Population attributes (from the First Destination Survey; NULL when unknown)
    gender          text,
    ethnicity       text,
    visa_status     text,                     -- international students
    veteran_status  text,
    first_generation boolean,
    athlete_status  text,
    created_at      timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_dim_student_n_number UNIQUE (n_number)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_dim_student_symplicity_id
    ON dim_student (symplicity_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_dim_student_handshake_id
    ON dim_student (handshake_id);
-- Reports identify students by email, so it must be unique (case-insensitive).
CREATE UNIQUE INDEX IF NOT EXISTS uq_dim_student_email
    ON dim_student (lower(student_email));

-- Analysis view: no N-number, no names, no email. Use this for reports and the app.
CREATE OR REPLACE VIEW v_student AS
SELECT student_id, major_id, class_level, degree_level, status,
       is_alumnus, graduation_date, created_at
FROM dim_student;


-- ---------------------------------------------------------------------
-- FACT TABLES
-- source_system    = symplicity | handshake | manual (where the row came from).
-- source_record_id = the record's ID in that system, used to avoid loading
--                    the same record twice (unique per source_system).
-- loaded_at        = when the row was loaded into this database.
-- ---------------------------------------------------------------------

-- One row per student per engagement (appointment, workshop, event, fair, ...).
-- Month / academic year are derived from event_date when reporting.
-- session_id links attendance to its event session (dim_event); NULL for
-- appointments. Handshake appointments carry a source_record_id; Symplicity
-- counseling reports do not.
CREATE TABLE IF NOT EXISTS fact_engagement (
    event_id            int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    student_id          int  NOT NULL REFERENCES dim_student (student_id),
    event_type_id       int  NOT NULL REFERENCES dim_eventtype (event_type_id),
    staff_id            int  REFERENCES dim_staff (staff_id),
    session_id          int  REFERENCES dim_event (session_id),
    event_date          date NOT NULL,
    event_time          time,
    kiosk_check_in_time time,
    event_name          text,                 -- workshop / event title; NULL for counseling
    status              text,                 -- source status text (Approved, Completed, ...)
    checked_in          boolean,              -- attended (Handshake Checked In / kiosk)
    cancelled           boolean NOT NULL DEFAULT false,
    walk_in             boolean NOT NULL DEFAULT false,
    meeting_format      text,                 -- in person | virtual | phone
    source_system       text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id    text,
    loaded_at           timestamptz NOT NULL DEFAULT now()
);

-- Duplicate protection without a source ID: the same student, type, date,
-- time and name is one engagement. Re-loading a report adds nothing.
-- Rows that have a source ID (Handshake) are guarded by uq_fact_engagement_src.
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_engagement_natural
    ON fact_engagement (student_id, event_type_id, event_date,
                        COALESCE(event_time, TIME '00:00'),
                        COALESCE(event_name, ''))
    WHERE source_record_id IS NULL;

CREATE TABLE IF NOT EXISTS fact_studyabroad (
    participation_id int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    student_id       int  NOT NULL REFERENCES dim_student (student_id),
    term_id          int  NOT NULL REFERENCES dim_term (term_id),
    program_name     text NOT NULL,
    program_location text,
    source_system    text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id text,
    loaded_at        timestamptz NOT NULL DEFAULT now()
);

-- Handshake "Experiences" (approved internships) and Symplicity placements.
CREATE TABLE IF NOT EXISTS fact_internship (
    internship_id    int     PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    student_id       int     NOT NULL REFERENCES dim_student (student_id),
    employer_id      int     NOT NULL REFERENCES dim_employer (employer_id),
    term_id          int     NOT NULL REFERENCES dim_term (term_id),
    for_credit       boolean NOT NULL,
    start_date       date    NOT NULL,
    end_date         date,
    job_title        text,
    status           text,
    job_type         text,
    salary           numeric,
    location         text,
    offer_accepted   boolean,
    source_system    text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id text,
    loaded_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS fact_facultysponsor (
    faculty_id       int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    internship_id    int  NOT NULL REFERENCES fact_internship (internship_id),
    term_id          int  NOT NULL REFERENCES dim_term (term_id),
    faculty_name     text NOT NULL,
    course_label     text,
    source_system    text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id text,
    loaded_at        timestamptz NOT NULL DEFAULT now()
);

-- Employer participation: career fair registrations, info sessions,
-- recruitment consultations, interview schedules.
CREATE TABLE IF NOT EXISTS fact_employeractivity (
    activity_id      int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    employer_id      int  NOT NULL REFERENCES dim_employer (employer_id),
    term_id          int  NOT NULL REFERENCES dim_term (term_id),
    staff_id         int  REFERENCES dim_staff (staff_id),
    session_id       int  REFERENCES dim_event (session_id),
    activity_type    text NOT NULL,
    activity_date    date NOT NULL,
    status           text,
    source_system    text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id text,
    loaded_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS fact_jobposting (
    posting_id         int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    employer_id        int  NOT NULL REFERENCES dim_employer (employer_id),
    term_id            int  NOT NULL REFERENCES dim_term (term_id),
    date_posted        date NOT NULL,
    applications_count int  NOT NULL,
    source_system      text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id   text,
    loaded_at          timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS fact_gradacceptance (
    student_id       int  NOT NULL REFERENCES dim_student (student_id),
    program_id       int  NOT NULL REFERENCES dim_gradprogram (program_id),
    term_id          int  NOT NULL REFERENCES dim_term (term_id),
    acceptance_date  date NOT NULL,
    source_system    text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id text,
    loaded_at        timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (student_id, program_id, term_id)
);

CREATE TABLE IF NOT EXISTS fact_studentaward (
    student_id       int  NOT NULL REFERENCES dim_student (student_id),
    award_id         int  NOT NULL REFERENCES dim_award (award_id),
    term_id          int  NOT NULL REFERENCES dim_term (term_id),
    amount_awarded   numeric,
    award_date       date NOT NULL,
    source_system    text NOT NULL DEFAULT 'symplicity'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id text,
    loaded_at        timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (student_id, award_id, term_id)
);

-- One row per First Destination Survey response (Handshake FDS 2020-2025):
-- what a graduate did after NCF. employer_id / program_id are filled only
-- when the text matches an existing employer or grad program.
CREATE TABLE IF NOT EXISTS fact_firstdestination (
    response_id            int  PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    student_id             int  NOT NULL REFERENCES dim_student (student_id),
    employer_id            int  REFERENCES dim_employer (employer_id),
    program_id             int  REFERENCES dim_gradprogram (program_id),
    survey_round           text NOT NULL,        -- e.g. 'FDS Jan_May_August 2025'
    response_date          date,
    outcome                text,                 -- Employed | Continuing education | ...
    employment_category    text,
    employment_type        text,
    employer_name          text,
    employer_industry      text,
    job_function           text,
    job_position           text,
    salary                 numeric,
    found_through_handshake boolean,
    continuing_ed_school   text,
    source_system          text NOT NULL DEFAULT 'handshake'
        CHECK (source_system IN ('symplicity', 'handshake', 'manual')),
    source_record_id       text,
    loaded_at              timestamptz NOT NULL DEFAULT now()
);

-- Duplicate protection: a source record can be loaded only once per system.
-- (NULL source_record_id is allowed for manually entered rows.)
CREATE UNIQUE INDEX IF NOT EXISTS uq_dim_event_src             ON dim_event             (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_engagement_src       ON fact_engagement       (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_studyabroad_src      ON fact_studyabroad      (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_internship_src       ON fact_internship       (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_facultysponsor_src   ON fact_facultysponsor   (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_employeractivity_src ON fact_employeractivity (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_jobposting_src       ON fact_jobposting       (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_gradacceptance_src   ON fact_gradacceptance   (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_studentaward_src     ON fact_studentaward     (source_system, source_record_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_fact_firstdestination_src ON fact_firstdestination (source_system, source_record_id);


-- ---------------------------------------------------------------------
-- CHECK (expected: 20 tables, 30 foreign keys)
-- ---------------------------------------------------------------------
SELECT
  (SELECT count(*) FROM information_schema.tables
    WHERE table_schema = 'career_center'
      AND table_type = 'BASE TABLE')                            AS tables,
  (SELECT count(*) FROM information_schema.table_constraints
    WHERE table_schema = 'career_center'
      AND constraint_type = 'FOREIGN KEY')                      AS foreign_keys;
