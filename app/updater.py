"""Refresh the database from Symplicity (the "Update data" button).

What it does, in one database transaction:
  1. Re-runs the saved report "Counseling Appointments (All)" and reads it.
     (The report is used instead of the plain API because the API leaves out
     cancelled appointments.) If the report cannot be re-run, the last run is used.
  2. Reads /v1/students and adds students that are not in the database yet,
     using the same cleaning rules as scripts/python/prep_symplicity_students.py.
  3. Loads the appointments into fact_engagement: new ones are inserted, changed
     ones are updated (same rules as scripts/sql/2_load/engagement_2_load.sql).
     Students are matched on email; rows with no matching student are counted
     as "rejected", never silently dropped.

Safe to run twice: rows are keyed on the Symplicity record id.
Names, emails and N-numbers exist only inside this function (a temp table that
is dropped at the end). Only counts are returned.

Write access is NOT the public `analyst` role. Credentials come from
PGADMIN_USER and PGADMIN_PASSWORD (PGHOST / PGPORT / PGDATABASE are shared).
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

REPORT_ID = os.environ.get("SYMPLICITY_REPORT_ID", "")   # Counseling Appointments (All)
STAFF_SURNAMES = re.compile(os.environ.get("STAFF_SURNAMES_REGEX", r"(?!)"), re.I)   # staff with student portal access
TEST_NAME = re.compile(r"^001|SympTester|001Test", re.I)
TEST_EMAIL = re.compile(r"@test\.edu$|^ven_symplicity@", re.I)

# Report columns the load needs -> staging column (matched by header name, not position).
REPORT_COLS = {
    "email": "student_email", "counseling_type": "counseling_type",
    "meeting format": "meeting_format", "counseling date": "counseling_date",
    "counseling time": "counseling_time", "counselor": "counselor",
    "appointment cancelled": "appointment_cancelled", "walk-in appointment?": "walk_in",
    "kiosk check in time": "kiosk_check_in_time",
    "career counseling id": "career_counseling_id", "approved": "approved",
}
STG_COLS = list(REPORT_COLS.values())


def _cfg(name, default=None):
    """Setting from the environment, then from Streamlit secrets (when running in the app)."""
    v = os.environ.get(name)
    if v:
        return v.strip()
    try:
        import streamlit as st
        return str(st.secrets[name]).strip()
    except Exception:
        return default


def is_configured() -> dict:
    """Which pieces are set up (True/False only, never the values)."""
    return {
        "Symplicity access": bool(_cfg("SYMPLICITY_INSTANCE") and _cfg("SYMPLICITY_API_TOKEN")),
        "Database write access": bool(_cfg("PGADMIN_USER") and _cfg("PGADMIN_PASSWORD")),
    }


# ---------------------------------------------------------------- Symplicity API
class UpdateError(Exception):
    """A problem with a plain-language message that is safe to show to the user."""


def _api(method, path, tries=4):
    inst, tok = _cfg("SYMPLICITY_INSTANCE"), _cfg("SYMPLICITY_API_TOKEN")
    if not inst or not tok:
        raise UpdateError("Symplicity access is not set up (SYMPLICITY_INSTANCE / SYMPLICITY_API_TOKEN).")
    headers = {"Authorization": f"Token {tok}", "Accept": "application/json"}
    body = None
    if method == "PUT":                      # starting a report run needs no options, only a body
        body, headers["Content-Type"] = b"{}", "application/json"
    req = urllib.request.Request(
        f"https://{inst}.symplicity.com/api/public{path}", method=method, data=body, headers=headers)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                body = r.read()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < tries - 1:     # rate limit: wait and retry
                time.sleep(2 * (attempt + 1))
                continue
            raise UpdateError(f"Symplicity answered {e.code} {e.reason} for {method} {path.split('?')[0]}.") from None
        except urllib.error.URLError as e:
            raise UpdateError(f"Could not reach Symplicity ({e.reason}).") from None


def _all(path, per_page=500):
    rows, page = [], 1
    while True:
        d = _api("GET", f"{path}?page={page}&perPage={per_page}")
        rows += d["models"]
        if len(rows) >= d["total"] or not d["models"]:
            return rows
        page += 1
        time.sleep(0.3)


def fetch_report(say, rerun=True, wait_seconds=180):
    """Re-run the report (if allowed) and return (headers, rows, last_run_text, rerun_ok)."""
    before = _api("GET", f"/v1/reports/{REPORT_ID}/details")
    rerun_ok = False
    if rerun:
        say("Asking Symplicity to re-run the appointments report...")
        try:
            _api("PUT", f"/v1/reports/{REPORT_ID}/run", tries=1)
            deadline = time.time() + wait_seconds
            while time.time() < deadline:
                time.sleep(5)
                try:
                    d = _api("GET", f"/v1/reports/{REPORT_ID}/details", tries=1)
                except UpdateError:          # 404 while the new run is still being built
                    continue
                if d.get("created") != before.get("created") and \
                        str(d.get("status", "")).lower().startswith("complete"):
                    before, rerun_ok = d, True
                    break
            if not rerun_ok:
                say("The report did not finish in time; using its last completed run.")
        except UpdateError as e:
            say(f"Could not re-run the report ({e}) Using its last completed run.")
    if not before.get("headers"):
        raise UpdateError("The Symplicity report came back empty.")
    return before["headers"], before["data"], str(before.get("created", "")), rerun_ok


def report_to_rows(headers, data):
    """Pick the needed columns by header name; blank and '-' become None."""
    idx = {str(h).strip().lower(): i for i, h in enumerate(headers)}
    missing = [h for h in REPORT_COLS if h not in idx]
    if missing:
        raise UpdateError("The report no longer has these columns: " + ", ".join(missing))
    pos = [idx[h] for h in REPORT_COLS]
    out = []
    for row in data:
        vals = []
        for p in pos:
            v = row[p] if p < len(row) else None
            v = None if v is None else str(v).strip()
            vals.append(None if v in ("", "-") else v)
        out.append(tuple(vals))
    return out


# ---------------------------------------------------------------- students
def _label(x):
    return (x.get("label") or x.get("id")) if isinstance(x, dict) else None


def clean_students(api_students):
    """Same decisions as prep_symplicity_students.py. Returns rows for staging."""
    out, seen_email, seen_n = [], set(), set()
    for s in api_students:
        email = (s.get("email") or "").strip().lower()
        n = s.get("schoolStudentId")
        last = s.get("lastName") or ""
        if STAFF_SURNAMES.match(last) or TEST_NAME.search(last) or TEST_EMAIL.search(email):
            continue
        if not n or not re.fullmatch(r"N\d{8}", str(n)) or not email:
            continue
        if email in seen_email or n in seen_n:
            continue
        seen_email.add(email)
        seen_n.add(n)
        cls = _label(s.get("classLevel")) or "Unknown"
        out.append((
            str(s["id"]), n, s.get("firstName"), s.get("lastName"), email,
            "; ".join(filter(None, (_label(m) for m in s.get("majors") or []))),
            cls, _label(s.get("degreeLevel")) or "Unknown",
            "; ".join(filter(None, (_label(m) for m in s.get("status") or []))) or "Unknown",
            "true" if (s.get("alum") or cls == "Alumni") else "false",
            (s.get("graduationDate") or "")[:10], _label(s.get("gender")),
        ))
    return out


# ---------------------------------------------------------------- database
def _connect():
    user, pw = _cfg("PGADMIN_USER"), _cfg("PGADMIN_PASSWORD")
    if not user or not pw:
        raise UpdateError("Database write access is not set up (PGADMIN_USER / PGADMIN_PASSWORD).")
    return psycopg.connect(
        host=_cfg("PGHOST"), port=_cfg("PGPORT", "5432"), dbname=_cfg("PGDATABASE", "postgres"),
        user=user, password=pw, sslmode="require", connect_timeout=20)


TYPE_MAP = [
    ("Global Education/Study Abroad/National Student Exchange Application Strategy & Review", "Explore & Apply: International Education/Study Abroad/National Student Exchange"),
    ("Fellowships & Scholarships Application Strategy & Review", "Explore & Apply: Fellowships & Scholarships"),
    ("Mock Interview for Fellowships or Scholarships", "Explore & Apply: Fellowships & Scholarships"),
    ("Prepare for Thesis: Get Started & Develop a Plan", "Prepare for Thesis & Bacc Exam Practice"),
    ("Prepare for Thesis: Accountability Check-In", "Prepare for Thesis & Bacc Exam Practice"),
    ("Explore Pre-Health Careers", "Pre-Health Career Planning & Strategies for Success"),
    ("Personal Statement Writing (Graduate & Professional School)", "Post-Grad Planning"),
    ("Explore Graduate/Professional School", "Post-Grad Planning"),
    ("Prepare Your Strategic Career Plan", "Develop Your Job and/or Internship Search Strategy"),
    ("Cover Letter Writing for Beginners", "Professional Document Writing for Beginners"),
]

SQL_STUDENTS = """
INSERT INTO dim_major (major_name)
SELECT DISTINCT ON (lower(trim(s.major_name))) trim(s.major_name)
FROM stg_upd_student s
WHERE trim(s.major_name) <> ''
  AND NOT EXISTS (SELECT 1 FROM dim_major m WHERE lower(m.major_name) = lower(trim(s.major_name)))
ORDER BY lower(trim(s.major_name)), trim(s.major_name);

INSERT INTO dim_student
  (symplicity_id, n_number, first_name, last_name, student_email, major_id,
   class_level, degree_level, status, is_alumnus, graduation_date, gender)
SELECT s.symplicity_id, s.n_number, s.first_name, s.last_name, s.student_email,
       COALESCE(m.major_id, 1), s.class_level, s.degree_level, s.status,
       s.is_alumnus::boolean, NULLIF(s.graduation_date, '')::date, NULLIF(s.gender, '')
FROM stg_upd_student s
LEFT JOIN dim_major m ON lower(m.major_name) = lower(trim(s.major_name))
WHERE NOT EXISTS (SELECT 1 FROM dim_student d WHERE lower(d.student_email) = lower(s.student_email))
  AND NOT EXISTS (SELECT 1 FROM dim_student d WHERE d.n_number = s.n_number)
  AND NOT EXISTS (SELECT 1 FROM dim_student d WHERE d.symplicity_id = s.symplicity_id)
"""

SQL_TYPED = """
CREATE TEMP TABLE stg_typed ON COMMIT DROP AS
SELECT s.*, base.t AS base_label,
       COALESCE(m.new_type, base.t, '(no type in Symplicity)') AS event_type
FROM stg_upd_counseling s
CROSS JOIN LATERAL (
  SELECT NULLIF(trim(regexp_replace(regexp_replace(s.counseling_type,
           '\\s*\\(archived\\)\\s*$', ''), '\\s*\\(\\d+ mins\\)\\s*$', '')), '') AS t) base
LEFT JOIN type_map m ON m.old_type = base.t
"""

SQL_STAFF = """
CREATE TEMP TABLE staff_match ON COMMIT DROP AS
SELECT DISTINCT ON (c.counselor) c.counselor, st.staff_id
FROM (
  SELECT counselor,
         lower(left(nm, 1) || replace(substr(nm, position(' ' in nm) + 1), ' ', '')) AS k
  FROM (SELECT DISTINCT counselor,
               regexp_replace(trim(counselor), '\\s*\\(.*\\)\\s*$', '') AS nm
        FROM stg_upd_counseling WHERE counselor IS NOT NULL) x
) c
JOIN dim_staff st
  ON lower(left(st.first_name, 1) || replace(st.last_name, ' ', '')) LIKE c.k || '%'
ORDER BY c.counselor, st.staff_id
"""

SQL_LOAD = """
WITH matched AS (
  SELECT d.student_id, et.event_type_id, sm.staff_id,
         to_date(s.counseling_date, 'Mon DD, YYYY') AS event_date,
         CASE WHEN s.counseling_time IS NOT NULL
              THEN to_timestamp(s.counseling_time, 'HH12:MI AM')::time END AS event_time,
         CASE WHEN s.kiosk_check_in_time IS NOT NULL
              THEN to_timestamp(s.kiosk_check_in_time, 'Mon DD, YYYY, HH12:MI AM')::time END AS kiosk_time,
         (s.kiosk_check_in_time IS NOT NULL) AS checked_in,
         (s.appointment_cancelled = 'Yes') AS cancelled,
         (s.walk_in = 'Yes') AS walk_in,
         lower(replace(s.meeting_format, '-', ' ')) AS meeting_format,
         CASE WHEN s.appointment_cancelled = 'Yes' THEN 'Cancelled'
              ELSE COALESCE(s.approved, 'Approved') END AS status,
         s.career_counseling_id AS rec_id
  FROM stg_typed s
  JOIN dim_student d    ON lower(d.student_email) = lower(s.student_email)
  JOIN dim_eventtype et ON et.subtype = s.event_type
  LEFT JOIN staff_match sm ON sm.counselor = s.counselor
  WHERE s.counseling_date IS NOT NULL AND s.career_counseling_id IS NOT NULL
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
    WHERE (fact_engagement.student_id, fact_engagement.event_type_id, fact_engagement.staff_id,
           fact_engagement.event_date, fact_engagement.event_time, fact_engagement.kiosk_check_in_time,
           fact_engagement.status, fact_engagement.checked_in, fact_engagement.cancelled,
           fact_engagement.walk_in, fact_engagement.meeting_format)
          IS DISTINCT FROM
          (EXCLUDED.student_id, EXCLUDED.event_type_id, EXCLUDED.staff_id,
           EXCLUDED.event_date, EXCLUDED.event_time, EXCLUDED.kiosk_check_in_time,
           EXCLUDED.status, EXCLUDED.checked_in, EXCLUDED.cancelled,
           EXCLUDED.walk_in, EXCLUDED.meeting_format)
  RETURNING (xmax = 0) AS inserted
)
SELECT (SELECT count(*) FROM matched),
       (SELECT count(*) FROM ins WHERE inserted),
       (SELECT count(*) FROM ins WHERE NOT inserted)
"""


def run_update(dry_run=True, rerun_report=True, progress=None) -> dict:
    """Pull from Symplicity and load. dry_run=True does everything, then rolls back.

    Returns counts only. Raises UpdateError with a plain-language message on problems.
    """
    say = progress or (lambda msg: None)

    headers, data, last_run, rerun_ok = fetch_report(say, rerun=rerun_report)
    rows = report_to_rows(headers, data)
    say(f"Read {len(rows):,} appointments from the report.")

    say("Reading the student list from Symplicity...")
    students = clean_students(_all("/v1/students"))
    say(f"Read {len(students):,} student records.")

    say("Connecting to the database...")
    try:
        conn = _connect()
    except psycopg.Error as e:
        raise UpdateError(f"Could not connect to the database ({type(e).__name__}).") from None

    try:
        with conn:                      # one transaction: commits on success, rolls back on error
            cur = conn.cursor()
            cur.execute("SET LOCAL search_path TO career_center")
            before = _snapshot(cur)

            # students
            cur.execute("""CREATE TEMP TABLE stg_upd_student (
                symplicity_id text, n_number text, first_name text, last_name text, student_email text,
                major_name text, class_level text, degree_level text, status text, is_alumnus text,
                graduation_date text, gender text) ON COMMIT DROP""")
            with cur.copy("COPY stg_upd_student FROM STDIN") as cp:
                for r in students:
                    cp.write_row(r)
            cur.execute(SQL_STUDENTS)

            # appointments
            cur.execute(f"CREATE TEMP TABLE stg_upd_counseling ({', '.join(c + ' text' for c in STG_COLS)}) ON COMMIT DROP")
            with cur.copy(f"COPY stg_upd_counseling ({', '.join(STG_COLS)}) FROM STDIN") as cp:
                for r in rows:
                    cp.write_row(r)

            cur.execute("CREATE TEMP TABLE type_map (old_type text PRIMARY KEY, new_type text NOT NULL) ON COMMIT DROP")
            cur.executemany("INSERT INTO type_map VALUES (%s, %s)", TYPE_MAP)
            cur.execute(SQL_TYPED)
            cur.execute("""SELECT string_agg(DISTINCT t.counseling_type, '; ') FROM stg_typed t
                           WHERE t.counseling_type ~ '\\(archived\\)'
                             AND NOT EXISTS (SELECT 1 FROM type_map m WHERE m.old_type = t.base_label)""")
            bad = cur.fetchone()[0]
            if bad:
                raise UpdateError("Symplicity has an archived appointment type that is not in the grouping "
                                  f"yet: {bad}. Add it to TYPE_MAP in app/updater.py and try again.")

            cur.execute("""INSERT INTO dim_eventtype (subtype, category)
                           SELECT DISTINCT event_type, 'Counseling' FROM stg_typed
                           ON CONFLICT (subtype) DO NOTHING""")
            cur.execute(SQL_STAFF)
            cur.execute(SQL_LOAD)
            matched, inserted, updated = cur.fetchone()
            cur.execute("""SELECT count(*) FROM stg_upd_counseling s
                           WHERE s.career_counseling_id IS NOT NULL AND NOT EXISTS
                             (SELECT 1 FROM dim_student d WHERE lower(d.student_email) = lower(s.student_email))""")
            rejected = cur.fetchone()[0]
            cur.execute("""SELECT count(*) FROM stg_upd_counseling s
                           LEFT JOIN staff_match sm ON sm.counselor = s.counselor
                           WHERE s.counselor IS NOT NULL AND sm.staff_id IS NULL""")
            no_staff = cur.fetchone()[0]
            after = _snapshot(cur)

            if dry_run:
                conn.rollback()
    except psycopg.Error as e:
        raise UpdateError(f"The database rejected the load, so nothing was changed "
                          f"({type(e).__name__}: {str(e).splitlines()[0][:200]}).") from None
    finally:
        conn.close()

    return {
        "dry_run": dry_run, "report_rerun": rerun_ok, "report_last_run": last_run,
        "report_rows": len(rows), "appointments_matched": matched,
        "appointments_new": inserted, "appointments_changed": updated,
        "appointments_rejected": rejected, "counselor_not_matched": no_staff,
        "students_new": after["students"] - before["students"],
        "students_before": before["students"], "students_after": after["students"],
        "engagements_before": before["engagements"], "engagements_after": after["engagements"],
        "latest_date": after["latest"],
    }


def _snapshot(cur):
    cur.execute("""SELECT (SELECT count(*) FROM dim_student),
                          (SELECT count(*) FROM fact_engagement WHERE NOT cancelled),
                          (SELECT max(event_date) FROM fact_engagement
                           WHERE NOT cancelled AND event_date <= current_date)""")
    s, e, d = cur.fetchone()
    return {"students": s, "engagements": e, "latest": d}
