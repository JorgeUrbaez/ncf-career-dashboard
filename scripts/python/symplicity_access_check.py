"""
Symplicity CSM API access check: which resources can this token read?
One call per resource (perPage=1). Prints status and total record count
only, never record contents.
Usage (project root): .venv\\Scripts\\python scripts\\python\\symplicity_access_check.py
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv()
instance = os.getenv("SYMPLICITY_INSTANCE", "").strip()
token = os.getenv("SYMPLICITY_API_TOKEN", "").strip()
if not instance or not token:
    sys.exit("Fill SYMPLICITY_INSTANCE and SYMPLICITY_API_TOKEN in .env first.")

BASE = f"https://{instance}.symplicity.com/api/public"
RESOURCES = [
    ("Counseling", "/v1/counsel"),
    ("Student", "/v1/students"),
    ("Staff", "/v1/staff"),
    ("Faculty", "/v1/faculty"),
    ("Employer", "/v1/employers"),
    ("Contact", "/v1/contacts"),
    ("Employer registration", "/v1/employer-registrations"),
    ("Job", "/v1/jobs"),
    ("Experiential learning", "/v1/experiential-learning"),
    ("Work term", "/v1/experiential-learning-work-term"),
    ("Career outcome", "/v1/career-outcomes"),
    ("Career fair", "/v1/careerfairs"),
    ("Information session", "/v1/info-sessions"),
    ("Workshop", "/v1/workshops"),
    ("Calendar event", "/v1/calendar-events"),
    ("OCR schedule", "/v1/ocr-schedules"),
    ("Report", "/v1/reports"),
]

print(f"{'resource':<24}{'status':<8}total")
for name, path in RESOURCES:
    req = urllib.request.Request(
        f"{BASE}{path}?perPage=1",
        headers={"Authorization": f"Token {token}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.load(r)
            total = body.get("total", len(body)) if isinstance(body, dict) else len(body)
            print(f"{name:<24}{r.status:<8}{total}")
    except urllib.error.HTTPError as e:
        print(f"{name:<24}{e.code:<8}{e.reason}")
    except Exception as e:  # network problems
        print(f"{name:<24}{'ERR':<8}{type(e).__name__}")
    time.sleep(0.2)  # stay far below 10 calls/second
