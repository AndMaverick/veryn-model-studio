"""Run your own briefs through the model and print the metrics. briefs.json is a list of briefs in the Studio schema
(see GET /api/schema). Use the same file to compare another model by pointing a configured external model at it."""
import json, sys, time, urllib.request
BASE = "http://127.0.0.1:8765"


def post(path, body):
    return json.loads(urllib.request.urlopen(urllib.request.Request(BASE + path, data=json.dumps(body).encode()), timeout=60).read())


def get(path):
    return json.loads(urllib.request.urlopen(BASE + path, timeout=60).read())


briefs = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "briefs.json"))
run = post("/api/evaluations", {"set": "custom", "briefs": briefs, "model": "specialized", "name": "Script run"})
while True:
    j = get("/api/jobs/" + run["job"]["id"])["job"]
    print(j["status"], j["progress"])
    if j["status"] in ("done", "error", "cancelled"):
        break
    time.sleep(5)
print(json.dumps(get("/api/evaluations/" + run["run_id"])["summary"], indent=1))
