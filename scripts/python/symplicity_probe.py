"""
Symplicity CSM API probe: read-only, prints NO student data.

Prints (1) the counseling type picklist, (2) the field names of the
counseling object (custom fields show up here: look for walk-in / format /
cancelled), (3) the rate-limit headers. Use it to decide the event-type
grouping before any load is written.

Needs .env with SYMPLICITY_INSTANCE (the part before .symplicity.com) and
SYMPLICITY_API_TOKEN. Usage (project root):
    .venv\\Scripts\\python scripts\\python\\symplicity_probe.py
"""
import json
import os
import sys
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv()
instance = os.getenv("SYMPLICITY_INSTANCE", "").strip()
token = os.getenv("SYMPLICITY_API_TOKEN", "").strip()
if not instance or not token:
    sys.exit("Fill SYMPLICITY_INSTANCE and SYMPLICITY_API_TOKEN in .env first.")

BASE = f"https://{instance}.symplicity.com/api/public"


def get(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"Authorization": f"Token {token}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            limits = {k: v for k, v in r.headers.items() if k.lower().startswith("x-rate-limit")}
            return json.load(r), limits
    except urllib.error.HTTPError as e:
        sys.exit(f"{path}: HTTP {e.code} {e.reason}. 401/403 = token or rights; 404 = wrong instance or path; 429 = slow down.")


types, limits = get("/v1/picklists/counsel/type")
print(f"Counseling types ({len(types)}):")
for t in sorted(types, key=lambda x: str(x.get("value"))):
    print(f"  {t.get('id'):>4}  {t.get('value')}  (length {t.get('length')})")

fields, _ = get("/v1/fields/counsel")
print(f"\nCounseling fields ({len(fields)}): apiField | label | type | custom")
for f in sorted(fields, key=lambda x: (x.get("fieldCustom", False), x.get("apiField", ""))):
    print(f"  {f.get('apiField')} | {f.get('fieldLabel')} | {f.get('fieldType')} | {'custom' if f.get('fieldCustom') else 'standard'}")

print("\nRate limits:", limits or "(no headers returned)")
