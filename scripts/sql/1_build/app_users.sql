-- =====================================================================
-- Staff sign-in for the "Update data" page, and a log of who updated what.
-- Safe to re-run. scripts\python\add_user.py runs this file for you.
-- Passwords are never stored: only a salted scrypt hash.
-- The read-only `analyst` role must not see either table (see roles.sql).
-- =====================================================================
CREATE TABLE IF NOT EXISTS career_center.app_user (
    username       text PRIMARY KEY CHECK (username = lower(username) AND username <> ''),
    display_name   text NOT NULL,
    password_hash  text NOT NULL,
    active         boolean NOT NULL DEFAULT true,
    failed_tries   int NOT NULL DEFAULT 0,
    locked_until   timestamptz,
    last_login_at  timestamptz,
    created_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS career_center.update_log (
    update_id             int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username              text NOT NULL REFERENCES career_center.app_user (username),
    started_at            timestamptz NOT NULL DEFAULT now(),
    finished_at           timestamptz,
    practice              boolean NOT NULL,
    status                text NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'success', 'failed')),
    appointments_new      int,
    appointments_changed  int,
    appointments_rejected int,
    students_new          int,
    latest_date           date,
    message               text
);

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'analyst') THEN
    REVOKE ALL ON career_center.app_user, career_center.update_log FROM analyst;
  END IF;
END $$;
