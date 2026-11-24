"""Generate one email through the local Studio API. Studio must be running (double-click the launcher first)."""
import json, urllib.request
BASE = "http://127.0.0.1:8765"
brief = json.load(open("release_poc/3_Adapter/examples/example_brief.json"))
brief = brief[0] if isinstance(brief, list) else brief
req = urllib.request.Request(BASE + "/api/generate?wait=1", data=json.dumps({"brief": brief, "model": "specialized"}).encode())
job = json.loads(urllib.request.urlopen(req, timeout=900).read())["job"]
r = job["result"]
print("valid:", r["valid"], "attempts:", r["summary"]["attempts"], "seconds:", r["summary"]["seconds"])
print("subject:", r["spec"]["subject"] if r["spec"] else None)
open("email.html", "w").write(r["html"] or "")
