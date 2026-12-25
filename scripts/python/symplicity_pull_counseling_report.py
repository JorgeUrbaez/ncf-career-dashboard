"""Pull the saved report 'Counseling Appointments (All)' through the API (read-only).
Why the report and not /v1/counsel: the API omits cancelled appointments; the report has
cancelled, walk-in, meeting format and 'Career Counseling ID' (= the API record id).
The API returns the LAST RUN of the report: re-run it in the Symplicity report builder
first if you want fresh data. Writes data\symplicity\counseling_report.csv. Prints counts only.
Usage (project root): .venv\Scripts\python scripts\python\symplicity_pull_counseling_report.py
"""
import csv, json, os, sys, urllib.request, urllib.error
from collections import Counter
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
inst, tok = os.getenv("SYMPLICITY_INSTANCE", "").strip(), os.getenv("SYMPLICITY_API_TOKEN", "").strip()
if not inst or not tok:
    sys.exit("Fill SYMPLICITY_INSTANCE and SYMPLICITY_API_TOKEN in .env first.")
REPORT_ID = os.environ.get("SYMPLICITY_REPORT_ID", "")
req = urllib.request.Request(f"https://{inst}.symplicity.com/api/public/v1/reports/{REPORT_ID}/details",
                             headers={"Authorization": f"Token {tok}", "Accept": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=300) as r:
        j = json.load(r)
except urllib.error.HTTPError as e:
    sys.exit(f"HTTP {e.code} {e.reason}")

print("report status:", j["status"], "| last run:", j["created"], "| rows:", j["count"])
out = ROOT / "data" / "symplicity" / "counseling_report.csv"
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(j["headers"])
    w.writerows(j["data"])
h = j["headers"]
col = lambda n: [row[h.index(n)] for row in j["data"]]
print("cancelled:", Counter(col("Appointment Cancelled")))
print("walk-in:  ", Counter(col("Walk-in Appointment?")))
ids = col("Career Counseling ID")
print("blank record id:", sum(1 for i in ids if not i), "| duplicate ids:", len(ids) - len(set(ids)))
print("wrote", out)
