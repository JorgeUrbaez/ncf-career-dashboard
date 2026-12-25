"""Keep the free tiers awake: one query to Supabase, one visit to the Streamlit app.

Run by .github/workflows/keep-awake.yml on a schedule. Settings come from the
environment (GitHub secrets there, .env locally): PG* for the read-only
`analyst` login, APP_URL for the app. Prints counts only, never the settings.

    python scripts/python/keep_awake.py            # both
    python scripts/python/keep_awake.py db         # only the database
    python scripts/python/keep_awake.py app        # only the app
"""
import os
import sys
from pathlib import Path

APP_URL = os.environ.get("APP_URL") or "https://ncf-career-center.streamlit.app"
WAKE_BUTTON = "Yes, get this app back up"


def ping_db() -> None:
    import psycopg
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    except ImportError:
        pass                                    # on GitHub the settings are already in the environment
    with psycopg.connect(host=os.environ["PGHOST"], port=os.environ.get("PGPORT", "5432"),
                         dbname=os.environ.get("PGDATABASE", "postgres"), user=os.environ["PGUSER"],
                         password=os.environ["PGPASSWORD"], sslmode="require", connect_timeout=20) as conn:
        n = conn.execute("SELECT count(*) FROM career_center.fact_engagement").fetchone()[0]
    print(f"database awake: {n:,} appointment rows")


def visit_app() -> None:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.goto(APP_URL, wait_until="domcontentloaded", timeout=90_000)
        page.wait_for_timeout(8_000)
        wake = page.get_by_role("button", name=WAKE_BUTTON)
        if wake.count():
            print("app was asleep: waking it")
            wake.first.click()
            page.wait_for_timeout(90_000)         # give it time to boot
        else:
            print("app was awake")
        # the app itself runs inside an iframe; wait for its first heading
        frame = page.frame_locator("iframe").first
        try:
            frame.locator("h1").first.wait_for(timeout=120_000)
            print("app loaded:", frame.locator("h1").first.inner_text().replace("\n", " ")[:60])
        except Exception:
            print("app page opened, but its content did not appear in time")
        browser.close()


if __name__ == "__main__":
    what = sys.argv[1:] or ["db", "app"]
    failed = False
    for step, fn in (("db", ping_db), ("app", visit_app)):
        if step in what:
            try:
                fn()
            except Exception as e:                # report and keep going, so one failure does not hide the other
                failed = True
                print(f"{step} failed: {type(e).__name__}: {str(e).splitlines()[0][:150]}")
    sys.exit(1 if failed else 0)
