# NCF Career Center dashboard

A Postgres database and Streamlit dashboard for student appointment data at the New College of Florida Career Center.

**Live app:** https://ncf-career-center.streamlit.app/ (if it is asleep, click the wake button)

![Dashboard screenshot](docs/screenshot.png)

## What it is and who uses it

Appointment records lived in two systems, Handshake (2018 to July 2025) and Symplicity (August 2025 on). This project combines them and shows appointments, students served, repeat visits, walk-ins, appointment reasons, seasonality and a year-end estimate.

It was built for the Career Center's annual reporting and as a databases class project.

## How the data moves

```
Symplicity / Handshake  ->  staging tables  ->  star schema (Postgres)  ->  Streamlit dashboard
```

- Handshake: an export is prepared in Python, imported into a staging table, then loaded with SQL.
- Symplicity: a saved appointments report and the student list are read through its API and loaded through temporary staging tables in one transaction. Rows with no matching student are counted as rejected.
- The same update can be run from a script on a schedule (`scripts/python/daily_update.py`).
- The schema has 20 tables. Appointments are the fact table in use; other fact tables are defined for later data. Diagram: [docs/career_center_schema.svg](docs/career_center_schema.svg)

## Student privacy

- No student data is stored in this repository. Staff names, internal identifiers and the reference data file were removed or replaced for this public copy.
- The dashboard connects with a read-only role, `analyst`, that has no access to the student table, staging tables or account tables. It reads students through a view without names, emails or N-numbers.
- The dashboard shows counts only.
- Updating data needs separate write credentials and a staff sign-in (salted scrypt password hashes, lockout after five wrong tries, every run logged). The public deployment has no write credentials, so updating is turned off there.
- Known limitation: small groups are not suppressed in the charts.

## Tools

Python, Streamlit, pandas, Plotly, psycopg, PostgreSQL (Supabase), SQL.

## Run it

You need Python 3.12 and a Postgres database that already has the schema and data.

1. `python -m venv .venv`
2. `.venv\Scripts\pip install -r requirements.txt`
3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill it in.
4. `.venv\Scripts\streamlit run app\app.py`

To build the schema, run the scripts in `scripts/sql/1_build` (`reset_schema.sql` deletes the schema first), then `scripts/sql/2_load`. The reference data file is not included because it holds real names and emails, so the schema cannot be rebuilt from this repository alone.

## What I built

- The data model and SQL build and load scripts
- Python preparation and Symplicity API pull scripts
- The Streamlit dashboard, including the statistics (confidence intervals, two-proportion tests, year-end estimate)
- Staff sign-in, data update page and scheduled update

