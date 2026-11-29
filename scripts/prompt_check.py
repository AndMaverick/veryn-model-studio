"""Run chosen prompts from a JSON list against a running Studio and print validity, repairs and any repair note.
Usage: prompt_check.py BASE_URL prompts.json index [index ...]"""
import json, sys, time, urllib.request


def call(base, path, body=None):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.loads(r.read())


base, src, idx = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]]
items = json.load(open(src))
for i in idx:
    t = time.time()
    r = call(base, "/api/chat?wait=1", {"prompt": items[i]["prompt"], "allow_placeholders": True})
    c = r["job"]["result"]
    v = (c.get("versions") or [{}])[0]
    print(f"prompt {i}: state={c.get('state')} valid={v.get('valid')} seconds={time.time() - t:.0f} repairs={[x['path'] for x in v.get('studio_repairs', [])]} note={v.get('length_repair_note')} issues={[x['message'][:120] for x in v.get('issues', [])][:3]}", flush=True)
