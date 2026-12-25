"""List the field names of the Symplicity Student object (names only, no data)."""
import json, os, sys, urllib.request
from dotenv import load_dotenv

load_dotenv()
base = f"https://{os.getenv('SYMPLICITY_INSTANCE','').strip()}.symplicity.com/api/public"
req = urllib.request.Request(base + "/v1/fields/students",
    headers={"Authorization": f"Token {os.getenv('SYMPLICITY_API_TOKEN','').strip()}", "Accept": "application/json"})
with urllib.request.urlopen(req, timeout=60) as r:
    body = json.load(r)
items = body
for f in items:
    print(f.get("apiField"), "|", f.get("label"), "|", f.get("type"), "|", "custom" if f.get("fieldCustom") else "")
