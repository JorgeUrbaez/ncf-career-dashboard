"""Manage staff sign-ins for the dashboard's Update page.

    python scripts/python/add_user.py                 add a person, or reset their password
    python scripts/python/add_user.py --list          who has access and when they last signed in
    python scripts/python/add_user.py --off USERNAME  switch an account off (history is kept)

Needs PGADMIN_USER / PGADMIN_PASSWORD in .env. The password is typed hidden and
only its hash is stored. The first run creates the two tables it needs.
"""
import sys
from getpass import getpass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app"))
load_dotenv(ROOT / ".env")

import auth      # noqa: E402
import updater   # noqa: E402


def main():
    args = sys.argv[1:]
    conn = updater._connect()
    try:
        with conn:
            cur = conn.cursor()
            cur.execute((ROOT / "scripts/sql/1_build/app_users.sql").read_text(encoding="utf-8"))
            if args == ["--list"]:
                cur.execute("""SELECT username, display_name, active, last_login_at::date
                               FROM career_center.app_user ORDER BY username""")
                for u, name, active, seen in cur.fetchall():
                    print(f"{u:<20} {name:<30} {'on' if active else 'OFF':<4} last sign-in: {seen or 'never'}")
            elif len(args) == 2 and args[0] == "--off":
                cur.execute("UPDATE career_center.app_user SET active = false WHERE username = %s",
                            (args[1].strip().lower(),))
                print("Switched off." if cur.rowcount else "No such username.")
            elif not args:
                add(cur)
            else:
                print(__doc__)
    finally:
        conn.close()


def add(cur):
    username = input("Username (for example jsmith): ").strip().lower()
    name = input("Full name, as it should show in the update log: ").strip()
    if not username or not name:
        sys.exit("Both are needed. Nothing was saved.")
    password = getpass(f"Password (at least {auth.MIN_PASSWORD} characters, hidden as you type): ")
    if len(password) < auth.MIN_PASSWORD:
        sys.exit("Too short. Nothing was saved.")
    if getpass("Type it again: ") != password:
        sys.exit("They do not match. Nothing was saved.")
    cur.execute("""INSERT INTO career_center.app_user (username, display_name, password_hash)
                   VALUES (%s, %s, %s)
                   ON CONFLICT (username) DO UPDATE SET display_name = EXCLUDED.display_name,
                       password_hash = EXCLUDED.password_hash, active = true,
                       failed_tries = 0, locked_until = NULL""",
                (username, name, auth.hash_password(password)))
    print(f"Saved. {name} can now sign in on the Update data page as '{username}'.")


if __name__ == "__main__":
    main()
