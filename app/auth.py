"""Staff accounts for the Update page, and the log of who updated the data.

Uses the write connection (updater._connect); the public `analyst` role cannot
read these tables. Passwords are stored only as salted scrypt hashes. Accounts
are managed with scripts/python/add_user.py, never from the web page.
"""
import hashlib
import hmac
import os
from contextlib import contextmanager

import psycopg

import updater

MAX_TRIES, LOCK_MINUTES, MIN_PASSWORD = 5, 5, 10
_N, _R, _P = 2 ** 14, 8, 1


class AuthError(Exception):
    """A plain-language message that is safe to show."""


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${key.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, key = stored.split("$")
        got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p))
    except ValueError:
        return False
    return hmac.compare_digest(got.hex(), key)


_DUMMY = hash_password("not a real password")      # unknown names take as long as real ones


@contextmanager
def _db():
    """One committed transaction on the write connection."""
    try:
        conn = updater._connect()
        try:
            with conn:
                yield conn.cursor()
        finally:
            conn.close()
    except psycopg.errors.UndefinedTable:
        raise AuthError("No staff accounts exist yet. Create the first one with "
                        "scripts/python/add_user.py (see the How to page).") from None
    except updater.UpdateError as e:
        raise AuthError(str(e)) from None
    except psycopg.Error as e:
        raise AuthError(f"Could not reach the database ({type(e).__name__}).") from None


def sign_in(username: str, password: str) -> dict:
    username = username.strip().lower()
    problem = None
    with _db() as cur:
        cur.execute("""SELECT display_name, password_hash, active, coalesce(locked_until > now(), false)
                       FROM career_center.app_user WHERE username = %s FOR UPDATE""", (username,))
        row = cur.fetchone()
        ok = verify_password(password, row[1] if row else _DUMMY)
        if row and row[3]:
            problem = f"Too many wrong passwords. This account unlocks in {LOCK_MINUTES} minutes or less."
        elif not (row and row[2] and ok):
            problem = "That username and password do not match."
            if row:
                cur.execute("""UPDATE career_center.app_user SET
                        failed_tries = CASE WHEN failed_tries + 1 >= %(max)s THEN 0 ELSE failed_tries + 1 END,
                        locked_until = CASE WHEN failed_tries + 1 >= %(max)s
                                            THEN now() + make_interval(mins => %(mins)s) END
                    WHERE username = %(u)s""", {"max": MAX_TRIES, "mins": LOCK_MINUTES, "u": username})
        else:
            cur.execute("""UPDATE career_center.app_user
                           SET failed_tries = 0, locked_until = NULL, last_login_at = now()
                           WHERE username = %s""", (username,))
    if problem:                      # raised after the commit, so the failed try is counted
        raise AuthError(problem)
    return {"username": username, "name": row[0]}


def start_log(username: str, practice: bool) -> int:
    """Record that an update is starting. Refuses accounts that were switched off."""
    with _db() as cur:
        cur.execute("""INSERT INTO career_center.update_log (username, practice)
                       SELECT username, %s FROM career_center.app_user WHERE username = %s AND active
                       RETURNING update_id""", (practice, username))
        row = cur.fetchone()
    if not row:
        raise AuthError("This account has been switched off.")
    return row[0]


def finish_log(update_id: int, res: dict = None, message: str = None) -> None:
    res = res or {}
    with _db() as cur:
        cur.execute("""UPDATE career_center.update_log SET finished_at = now(), status = %s,
                           appointments_new = %s, appointments_changed = %s, appointments_rejected = %s,
                           students_new = %s, latest_date = %s, message = %s
                       WHERE update_id = %s""",
                    ("success" if res else "failed", res.get("appointments_new"), res.get("appointments_changed"),
                     res.get("appointments_rejected"), res.get("students_new"), res.get("latest_date"),
                     message[:300] if message else None, update_id))


_WHEN = "to_char({} AT TIME ZONE 'America/New_York', 'Mon FMDD, YYYY FMHH12:MI AM')"


def history(limit: int = 10):
    """(last real successful update or None, recent runs as a list of dicts). Times are Eastern."""
    with _db() as cur:
        cur.execute(f"""SELECT u.display_name, {_WHEN.format('l.finished_at')}
                        FROM career_center.update_log l JOIN career_center.app_user u USING (username)
                        WHERE l.status = 'success' AND NOT l.practice
                        ORDER BY l.finished_at DESC LIMIT 1""")
        last = cur.fetchone()
        cur.execute(f"""SELECT {_WHEN.format('l.started_at')} AS "When", u.display_name AS "Who",
                            CASE WHEN l.practice THEN 'Practice' ELSE 'Real update' END AS "Kind",
                            CASE l.status WHEN 'success' THEN 'Finished' WHEN 'failed' THEN 'Stopped'
                                 ELSE 'Did not finish' END AS "Result",
                            l.appointments_new AS "New", l.appointments_changed AS "Changed",
                            l.students_new AS "New students"
                        FROM career_center.update_log l JOIN career_center.app_user u USING (username)
                        ORDER BY l.update_id DESC LIMIT %s""", (limit,))
        cols = [c.name for c in cur.description]
        runs = [dict(zip(cols, r)) for r in cur.fetchall()]
    return last, runs
