"""
List the saved Symplicity reports (metadata only, never report data).
Prints id, title and the other non-sensitive attributes so we can see which
custom reports already exist.
Usage (project root): .venv\Scripts\python scripts\python\symplicity_list_reports.py
"""
import json
import os
import sys
import time
import urllib.request

from dotenv import load_dotenv

load_dotenv()
instance = os.getenv("SYMPLICITY_INSTANCE", "").strip()
token = os.getenv("SYMPLICITY_API_TOKEN", "").strip()
if not instance or not token:
    sys.exit("Fill SYMPLICITY_INSTANCE and SYMPLICITY_API_TOKEN in .env first.")

BASE = f"https://{instance}.symplicity.com/api/public"
reports, page = [], 1
while True:
    req = urllib.request.Request(
        f"{BASE}/v1/reports?perPage=100&page={page}",
        headers={"Authorization": f"Token {token}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.load(r)
    models = body.get("models", [])
    reports += models
    if len(reports) >= body.get("total", 0) or not models:
        break
    page += 1
    time.sleep(0.2)

print(f"{len(reports)} reports; keys of first: {sorted(reports[0].keys()) if reports else []}")
out = os.path.join("data", "symplicity", "symplicity_reports_list.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(reports, f, indent=1)
print("saved", out)
