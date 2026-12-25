"""Database access for the app. Connects as the read-only `analyst` role.

Credentials come from PG* variables in ../.env (never in code or git).
Every number is a live SQL query returning aggregates only: no names,
emails or N-numbers ever leave the database (v_student has none).

Rules kept in one place:
- Academic year (AY) = Jul 1 to Jun 30, named by the year it ends in.
- Cancelled rows are stored but never counted.
- "Total" = every engagement; "students" = each student once per period shown.
"""
import os
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

AY_END = "extract(year FROM e.event_date + interval '6 months')::int"   # AY rule
AY_LABEL = f"(({AY_END}) - 1) || '-' || right((({AY_END})::text), 2)"    # 2024-25

LEVEL = """CASE s.class_level
    WHEN 'Freshman' THEN 'First year' WHEN 'Sophomore' THEN 'Second year'
    WHEN 'Junior' THEN 'Third year' WHEN 'Senior' THEN 'Fourth year+'
    WHEN 'Masters' THEN 'Graduate' WHEN 'Alumni' THEN 'Alumni'
    ELSE 'Other / unknown' END"""

TYPE = "CASE WHEN t.subtype LIKE '(no type%' THEN 'Type not recorded' ELSE t.subtype END"

FORMAT = """CASE WHEN lower(e.meeting_format) LIKE '%person%' THEN 'In person'
    WHEN lower(e.meeting_format) LIKE '%online%' OR lower(e.meeting_format) LIKE '%virtual%'
         THEN 'Online'
    ELSE 'Phone, email or other' END"""

# Rows every question starts from.
FROM = """
FROM career_center.fact_engagement e
JOIN career_center.dim_eventtype t USING (event_type_id)
JOIN career_center.v_student s USING (student_id)
WHERE NOT e.cancelled
  AND e.event_date <= current_date"""   # booked-ahead appointments count only once they happen


def _cfg(name: str, default: str = None) -> str:
    """Setting from the environment (.env locally), then Streamlit secrets (when deployed)."""
    v = os.environ.get(name)
    if v:
        return v.strip()
    try:
        import streamlit as st
        return str(st.secrets[name]).strip()
    except Exception:
        if default is None:
            raise KeyError(f"{name} is not set (add it to .env or the app's Secrets)")
        return default


def query(sql: str) -> pd.DataFrame:
    with psycopg.connect(
        host=_cfg("PGHOST"),
        port=_cfg("PGPORT", "5432"),
        dbname=_cfg("PGDATABASE", "postgres"),
        user=_cfg("PGUSER"),
        password=_cfg("PGPASSWORD"),
        sslmode="require",
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            cols = [c.name for c in cur.description]
            return pd.DataFrame(cur.fetchall(), columns=cols)


def freshness() -> pd.DataFrame:
    """Newest appointment date in the data and the year being reported."""
    return query(f"""
        SELECT max(e.event_date) AS last_date,
               max({AY_END})     AS current_ay,
               max(e.loaded_at)  AS last_loaded
        {FROM}""")


def ay_summary() -> pd.DataFrame:
    """One row per academic year: totals, unique students, repeat share, walk-ins."""
    return query(f"""
        WITH b AS (SELECT e.student_id, e.walk_in, {AY_END} AS ay {FROM}),
        per AS (SELECT ay, student_id, count(*) AS n FROM b GROUP BY 1, 2),
        r AS (SELECT ay, count(*) AS students,
                     count(*) FILTER (WHERE n = 1) AS one_time,
                     count(*) FILTER (WHERE n >= 2) AS repeat,
                     round(avg(n), 2) AS avg_visits FROM per GROUP BY 1),
        t AS (SELECT ay, count(*) AS total, count(*) FILTER (WHERE walk_in) AS walk_ins
              FROM b GROUP BY 1)
        SELECT t.ay, (t.ay - 1) || '-' || right(t.ay::text, 2) AS year,
               t.total, r.students, r.one_time, r.repeat, r.avg_visits, t.walk_ins
        FROM t JOIN r USING (ay) ORDER BY t.ay""")


def dot_field() -> pd.DataFrame:
    """Counts behind the home page picture: year x walk-in x first visit of that year. No ids leave."""
    return query(f"""
        WITH b AS (
            SELECT {AY_END} AS ay, coalesce(e.walk_in, false) AS walk_in,
                   row_number() OVER (PARTITION BY e.student_id, {AY_END}
                                      ORDER BY e.event_date, e.event_time) = 1 AS first_visit
            {FROM})
        SELECT ay, walk_in, first_visit, count(*) AS n FROM b GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""")


def so_far() -> pd.DataFrame:
    """Current year vs the same stretch of last year (Jul 1 up to the same day)."""
    return query(f"""
        WITH cut AS (SELECT max(e.event_date) AS d, max({AY_END}) AS cur {FROM}),
        b AS (SELECT e.student_id, e.walk_in, {AY_END} AS ay, e.event_date {FROM})
        SELECT b.ay, count(*) AS total, count(DISTINCT student_id) AS students,
               count(*) FILTER (WHERE walk_in) AS walk_ins
        FROM b, cut
        WHERE b.ay IN (cut.cur, cut.cur - 1)
          AND b.event_date + ((cut.cur - b.ay) * interval '1 year') <= cut.d
        GROUP BY b.ay ORDER BY b.ay""")


def monthly_by_year() -> pd.DataFrame:
    """Month by month, one row per academic year, ordered Jul..Jun."""
    return query(f"""
        SELECT {AY_END} AS ay, {AY_LABEL} AS year,
               ((extract(month FROM e.event_date)::int + 5) % 12) + 1 AS month_idx,
               to_char(e.event_date, 'Mon') AS month,
               count(*) AS total, count(DISTINCT e.student_id) AS students
        {FROM} GROUP BY 1, 2, 3, 4 ORDER BY 1, 3""")


def weekday_by_month() -> pd.DataFrame:
    """Appointments per academic year, month and weekday (1 = Monday ... 7 = Sunday). Counts only.
    Also counts how many of each weekday fall in that month, so the app can average per open day."""
    return query(f"""
        SELECT {AY_END} AS ay,
               ((extract(month FROM e.event_date)::int + 5) % 12) + 1 AS month_idx,
               to_char(e.event_date, 'Mon') AS month,
               extract(isodow FROM e.event_date)::int AS dow,
               count(*) AS total,
               count(DISTINCT e.event_date) AS days_open
        {FROM} GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 4""")


def daily_cumulative() -> pd.DataFrame:
    """Appointments per day of the academic year (day 0 = Jul 1), one row per AY and day.
    The app turns this into the running total behind the race chart (counts only)."""
    return query(f"""
        SELECT {AY_END} AS ay,
               (e.event_date - make_date({AY_END} - 1, 7, 1)) AS day, count(*) AS n
        {FROM} GROUP BY 1, 2 ORDER BY 1, 2""")


def schema_counts() -> pd.DataFrame:
    """Row counts for the tables drawn on the About page (counts only, no records)."""
    return query(f"""
        SELECT 'fact_rows' AS k, count(*)::bigint AS n FROM career_center.fact_engagement
        UNION ALL SELECT 'cancelled', count(*) FROM career_center.fact_engagement WHERE cancelled
        UNION ALL SELECT 'students', count(*) FROM career_center.v_student
        UNION ALL SELECT 'types', count(*) FROM career_center.dim_eventtype
        UNION ALL SELECT 'staff', count(*) FROM career_center.dim_staff
        UNION ALL SELECT 'majors', count(*) FROM career_center.dim_major
        UNION ALL SELECT 'src:' || coalesce(e.source_system, '?'), count(*)
                   {FROM} GROUP BY e.source_system""")


def level_by_year() -> pd.DataFrame:
    return query(f"""
        SELECT {AY_END} AS ay, {AY_LABEL} AS year, {LEVEL} AS class_level,
               count(*) AS total, count(DISTINCT e.student_id) AS students
        {FROM} GROUP BY 1, 2, 3 ORDER BY 1, 3""")


def type_by_year() -> pd.DataFrame:
    return query(f"""
        SELECT {AY_END} AS ay, {AY_LABEL} AS year, {TYPE} AS appointment_type,
               count(*) AS total, count(DISTINCT e.student_id) AS students
        {FROM} GROUP BY 1, 2, 3 ORDER BY 1, 4 DESC""")


def access_by_year() -> pd.DataFrame:
    """Walk-in vs scheduled, and meeting format, per academic year."""
    return query(f"""
        SELECT {AY_END} AS ay, {AY_LABEL} AS year, {FORMAT} AS format,
               count(*) AS total,
               count(*) FILTER (WHERE e.walk_in) AS walk_ins
        {FROM} GROUP BY 1, 2, 3 ORDER BY 1, 3""")


def pace() -> pd.DataFrame:
    """For each full year (AY2021 on) and the current one: totals at the same calendar
    cutoff as today's latest date, and the full-year totals. Basis for projections."""
    return query(f"""
        WITH cut AS (SELECT max(e.event_date) AS d, max({AY_END}) AS cur {FROM}),
        b AS (SELECT e.student_id, e.event_date, {AY_END} AS ay {FROM})
        SELECT b.ay,
               count(*) AS full_total,
               count(DISTINCT student_id) AS full_students,
               count(*) FILTER (WHERE event_date <= cut.d - ((cut.cur - b.ay) * interval '1 year'))
                   AS sf_total,
               count(DISTINCT student_id) FILTER (
                   WHERE event_date <= cut.d - ((cut.cur - b.ay) * interval '1 year')) AS sf_students
        FROM b, cut WHERE b.ay BETWEEN 2021 AND cut.cur
        GROUP BY b.ay ORDER BY b.ay""")


def visit_bands() -> pd.DataFrame:
    """How many students came once, twice, three times... in each academic year (counts only)."""
    return query(f"""
        WITH b AS (SELECT e.student_id, {AY_END} AS ay {FROM}),
        per AS (SELECT ay, student_id, count(*) AS n FROM b GROUP BY 1, 2)
        SELECT ay,
               CASE WHEN n = 1 THEN '1 visit' WHEN n = 2 THEN '2 visits' WHEN n = 3 THEN '3 visits'
                    WHEN n <= 5 THEN '4 to 5 visits' ELSE '6 or more' END AS band,
               count(*) AS students
        FROM per GROUP BY 1, 2 ORDER BY 1, 2""")


def visit_stats() -> pd.DataFrame:
    """Distribution of appointments per student in each academic year (aggregates only)."""
    return query(f"""
        WITH b AS (SELECT e.student_id, {AY_END} AS ay {FROM}),
        per AS (SELECT ay, student_id, count(*) AS n FROM b GROUP BY 1, 2)
        SELECT ay, count(*) AS students, avg(n)::float AS mean, stddev_samp(n)::float AS sd,
               percentile_cont(0.5) WITHIN GROUP (ORDER BY n)::float AS median,
               percentile_cont(0.9) WITHIN GROUP (ORDER BY n)::float AS p90,
               max(n) AS max_n
        FROM per GROUP BY 1 ORDER BY 1""")
