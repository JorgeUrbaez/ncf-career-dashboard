"""
Column headers and row counts of every saved Symplicity report's LAST run.
Never prints or saves row data (FERPA). Writes data\symplicity\symplicity_report_headers.json.
Usage (project root): .venv\Scripts\python scripts\python\symplicity_report_headers.py
"""
import json, os, sys, time, urllib.request, urllib.error
from dotenv import load_dotenv

load_dotenv(".env")
base = f"https://{os.getenv('SYMPLICITY_INSTANCE','').strip()}.symplicity.com/api/public"
H = {"Authorization": f"Token {os.getenv('SYMPLICITY_API_TOKEN','').strip()}", "Accept": "application/json"}
reports = json.load(open(os.path.join("data", "symplicity", "symplicity_reports_list.json"), encoding="utf-8"))
out = {}
for rep in reports:
    try:
        req = urllib.request.Request(f"{base}/v1/reports/{rep['id']}/details", headers=H)
        with urllib.request.urlopen(req, timeout=120) as r:
            d = json.load(r)
        out[rep["label"] + " | " + rep["id"]] = {"rows": len(d.get("data", [])), "headers": d.get("headers", [])}
    except urllib.error.HTTPError as e:
        out[rep["label"] + " | " + rep["id"]] = {"error": e.code}
    time.sleep(0.3)
json.dump(out, open(os.path.join("data", "symplicity", "symplicity_report_headers.json"), "w", encoding="utf-8"), indent=1)
for k, v in out.items():
    print(k.split(" | ")[0], "|", v.get("rows", v.get("error")), "rows")
    if "headers" in v:
        print("   ", " ; ".join(v["headers"]))
