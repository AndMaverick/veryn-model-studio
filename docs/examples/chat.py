"""Minimal integration: send a plain language prompt, get an email, ask for a change. Studio must be running on this computer.
Usage: python docs/examples/chat.py "your prompt text"  (or pipe the prompt in on stdin)"""
import json, sys, urllib.request

BASE = "http://127.0.0.1:8765"


def post(path, body, timeout=1800):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        job = json.loads(urllib.request.urlopen(req, timeout=timeout).read())["job"]
    except urllib.error.HTTPError as e:   # plain English errors: {"error": ..., "hint": ...}
        sys.exit("Studio said: " + json.loads(e.read())["error"])
    if job["status"] != "done":
        sys.exit("Studio could not finish: " + str(job.get("error")))
    return job["result"]


prompt = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
chat = post("/api/chat?wait=1", {"prompt": prompt})                       # the model reads the prompt, then designs the email
if chat["state"] == "awaiting":                                           # something required was not in the prompt: it asks, it does not invent
    print("Studio needs:", *chat["questions"], sep="\n - ")
    chat = post(f"/api/chat/{chat['id']}/message?wait=1", {"message": "(use placeholders)", "allow_placeholders": True})
v = chat["current"]
if not v or not v["valid"]:                                               # the email did not pass every check: Studio says why and never ships it as finished
    print("Studio could not make an email that passes every check. Reasons:", *[i["message"] for i in (v or {}).get("issues", [])], sep="\n - ")
    sys.exit(1)
print("valid:", v["valid"], "| subject:", v["spec"]["subject"], "| seconds:", v["summary"]["seconds"])
print("lost or recovered from your prompt:", [l["token"] for l in chat["interpretation"]["report"]["ledger"] if l["status"] != "kept"])
open("email_v1.html", "w").write(v["html"])
chat = post(f"/api/chat/{chat['id']}/message?wait=1", {"message": "Make the subject line shorter."})   # a conversational revision creates a new version
open("email_v2.html", "w").write(chat["current"]["html"])
print("versions:", len(chat["versions"]), "| change scope:", chat["current"]["plan"]["scope"])
