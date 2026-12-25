"""
Pull Symplicity CSM API data to local CSVs (read-only).

Writes to data\\symplicity\\ (FERPA, gitignored):
  students.csv   one row per student (no phone, birthdate, gpa, address)
  staff.csv      one row per staff member
  counseling.csv one row per appointment; student_symplicity_id joins to students.csv
  counseling_types.csv  Symplicity's counseling type picklist
Free-text notes and record labels (which contain student names) are NOT saved.
Prints counts only, no student data.

Needs .env with SYMPLICITY_INSTANCE and SYMPLICITY_API_TOKEN. Usage (project root):
    .venv\\Scripts\\python scripts\\python\\symplicity_pull.py
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
instance = os.getenv("SYMPLICITY_INSTANCE", "").strip()
token = os.getenv("SYMPLICITY_API_TOKEN", "").strip()
if not instance or not token:
    sys.exit("Fill SYMPLICITY_INSTANCE and SYMPLICITY_API_TOKEN in .env first.")

BASE = f"https://{instance}.symplicity.com/api/public"
OUT = ROOT / "data" / "symplicity"
OUT.mkdir(parents=True, exist_ok=True)
PER_PAGE = 500


def get(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"Authorization": f"Token {token}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"{path}: HTTP {e.code} {e.reason} (429 = slow down, 401/403 = token)")


def get_all(path):
    """All records of a list endpoint, page by page (10 calls/second limit)."""
    rows, page = [], 1
    while True:
        d = get(f"{path}?page={page}&perPage={PER_PAGE}")
        rows += d["models"]
        if len(rows) >= d["total"] or not d["models"]:
            return rows
        page += 1
        time.sleep(0.3)


def label(x):
    return x["label"] if isinstance(x, dict) else ""


def labels(xs):
    return "; ".join(label(x) for x in xs or [])


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


# ---- students
students = get_all("/v1/students")
write(
    "students.csv",
    ["symplicity_id", "n_number", "email", "first_name", "last_name", "majors",
     "class_level", "degree_level", "status", "alum", "account_disabled",
     "graduation_date", "gender", "work_authorization", "last_modified"],
    [[s["id"], s.get("schoolStudentId"), (s.get("email") or "").lower(),
      s.get("firstName"), s.get("lastName"), labels(s.get("majors")),
      label(s.get("classLevel")), label(s.get("degreeLevel")),
      labels(s.get("status")), s.get("alum"), s.get("accountDisabled"),
      s.get("graduationDate"), s.get("gender"), s.get("workAuthorization"),
      s.get("lastModified")] for s in students],
)

# ---- staff
staff = get_all("/v1/staff")
write(
    "staff.csv",
    ["symplicity_id", "first_name", "last_name", "email", "last_modified"],
    [[s["id"], s.get("firstName"), s.get("lastName"), (s.get("email") or "").lower(),
      s.get("lastModified")] for s in staff],
)

# ---- counseling type picklist
types = get("/v1/picklists/counsel/type")  # a plain list, not paged
write("counseling_types.csv", ["type_id", "value", "length"], [[t["id"], t.get("value"), t.get("length")] for t in types])

# ---- counseling appointments
counsel = get_all("/v1/counsel")
write(
    "counseling.csv",
    ["symplicity_id", "student_symplicity_id", "counselor_ids", "type_id", "type_label",
     "status", "date", "time", "appointment_start_utc", "length_min",
     "kiosk_check_in_time", "is_joint", "last_modified"],
    [[c["id"], (c.get("student") or {}).get("id"),
      "; ".join(x["id"] for x in c.get("counselors") or []),
      (c.get("type") or {}).get("id"), label(c.get("type")), c.get("status"),
      c.get("date"), c.get("time"), c.get("appointmentStart"),
      label(c.get("appointmentLength")), c.get("kioskCheckInTime"),
      c.get("isJoint"), c.get("lastModified")] for c in counsel],
)

# ---- checks (counts only)
print()
print("status values:", dict(Counter(c.get("status") for c in counsel)))
dates = sorted(c["date"] for c in counsel if c.get("date"))
print("date range:", dates[0], "to", dates[-1], "| rows without date:", len(counsel) - len(dates))
ids = {s["id"] for s in students}
print("appointments whose student is not in /students:", sum(1 for c in counsel if (c.get("student") or {}).get("id") not in ids))
print("students without email:", sum(1 for s in students if not s.get("email")))
print("with kiosk check-in time:", sum(1 for c in counsel if c.get("kioskCheckInTime")))
staff_ids = {s["id"] for s in staff}
unknown = {x["id"] for c in counsel for x in c.get("counselors") or []} - staff_ids
print("counselor ids not in /staff:", len(unknown))
