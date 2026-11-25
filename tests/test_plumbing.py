"""Plumbing tests that run anywhere. They use the scripted stand-in backend, so they test Studio's code (API, validation,
rendering, storage, blind mode), NOT the model. Model behavior is tested on Apple silicon by scripts/run_acceptance.py."""
import json, time
from conftest import call
from studio import config, briefs as B, engine as eng, evals as E
import pathlib

V44 = json.loads((config.BENCH_DIR / "valid44.json").read_text())


def gen(base, brief, model="specialized"):
    s, r = call(base, "/api/generate?wait=1", {"brief": brief, "model": model})
    assert s == 200, r
    return r["job"]


def test_health_and_model(base):
    assert call(base, "/api/health")[1]["status"] == "ok"
    m = call(base, "/api/model")[1]
    assert m["specialized"]["base_revision"] == config.BASE_REVISION
    assert m["adapter_verified"]["all_match"] is True


def test_generate_validate_render(base):
    j = gen(base, V44[0])
    assert j["status"] == "done", j
    r = j["result"]
    assert r["valid"] and r["html"].lstrip().lower().startswith("<!doctype") or "<html" in r["html"].lower()
    s, v = call(base, "/api/validate", {"spec": r["spec"], "brief": V44[0]})
    assert v["valid"]
    s, rr = call(base, "/api/render", {"spec": r["spec"], "brief": V44[0]})
    assert s == 200 and "<html" in rr["html"].lower()


def test_invalid_spec_is_not_rendered(base):
    spec = json.loads((config.RECORDED_V20N_VALID44 / f"{V44[0]['id']}.json").read_text())
    spec["subject"] = "x" * 200
    s, r = call(base, "/api/render", {"spec": spec, "brief": V44[0]})
    assert s == 422 and "not pass" in r["error"]


def test_untuned_output_is_flagged_not_faked(base):
    j = gen(base, V44[1], "base")
    r = j["result"]
    assert r["valid"] is False and r["spec"] is None and r["html"] is None
    assert r["record"]["attempt_count"] == 3


def test_incomplete_brief_plain_error(base):
    s, r = call(base, "/api/generate", {"brief": {"brand": "X"}})
    assert s == 422 and "not complete" in r["error"]


def test_natural_language_roundtrip(base):
    s, r = call(base, "/api/briefs/parse", {"text": "Brand: Acme\nAudience: Admins\nFrom December 1, 2026 a second approver is needed over $50,000.\nButton: Add\nurl: https://example.com/a"})
    assert "footer" in r["unfilled"] and r["brief"]["must_include"] == ["December 1, 2026", "$50,000"]


def test_edit_revalidates(base):
    r = gen(base, V44[2])["result"]
    bad = dict(r["spec"], subject="y" * 300)
    s, e = call(base, f"/api/history/{r['id']}/edit", {"spec": bad})
    assert e["valid"] is False and e["edited"] and e["html"] is None
    s, e2 = call(base, f"/api/history/{r['id']}/edit", {"spec": r["spec"]})
    assert e2["valid"] and e2["edited"]


def test_evaluation_metrics_computed_not_constant(base):
    s, r = call(base, "/api/evaluations", {"set": "custom", "briefs": V44[:3], "model": "specialized", "name": "t"})
    jid = r["job"]["id"]
    for _ in range(100):
        j = call(base, f"/api/jobs/{jid}")[1]["job"]
        if j["status"] in ("done", "error"):
            break
        time.sleep(0.2)
    assert j["status"] == "done", j
    run = call(base, f"/api/evaluations/{r['run_id']}")[1]
    assert run["summary"]["briefs"] == 3 and run["summary"]["final_valid"] == 3
    assert run["label"] == "live run on this computer"
    csv = call.__globals__["urllib"].request.urlopen(base + f"/api/evaluations/{r['run_id']}/export?format=csv").read().decode()
    assert csv.count("\n") == 4


def test_import_validation():
    good, probs = E.parse_import("a.json", json.dumps(V44[:2]))
    assert len(good) == 2 and not probs
    bad, probs = E.parse_import("b.json", json.dumps([{"brand": "X"}]))
    assert not bad and probs
    csvtext = "brand,audience,goal,facts,cta_label,cta_url,footer_company,footer_address,unsubscribe_url\nAcme,Admins,Tell them,Fact one.;Fact two.,Go,https://e.com/a,Acme Inc,1 Main St,https://e.com/u\n"
    c, probs = E.parse_import("c.csv", csvtext)
    assert len(c) == 1 and not probs, probs
    j, probs = E.parse_import("d.jsonl", "\n".join(json.dumps(b) for b in V44[:3]))
    assert len(j) == 3
    _, probs = E.parse_import("e.json", "not json")
    assert probs


def test_blind_hides_identity_and_requires_votes(base):
    ids = []
    for b in V44[3:5]:
        s, r = call(base, "/api/comparisons?wait=1", {"brief": b, "sources": ["specialized", "recorded"]})
        assert r["job"]["status"] == "done", r
        ids.append(r["job"]["result"]["id"])
    s, sess = call(base, "/api/blind", {"name": "t", "comparisons": ids})
    assert s == 200, sess
    txt = json.dumps(sess)
    assert "specialized" not in txt.lower() and "recorded" not in txt.lower() and sess["items"][0]["brief_id"] is None
    s, r = call(base, f"/api/blind/{sess['id']}/reveal", {})
    assert s == 409
    for i in range(len(sess["items"])):
        s, _ = call(base, f"/api/blind/{sess['id']}/vote", {"index": i, "pick": "A", "reason": "cleaner"})
        assert s == 200
    s, r = call(base, f"/api/blind/{sess['id']}/reveal", {})
    assert s == 200 and r["session"]["revealed"]
    assert all(o["provenance"] in ("live", "recorded") for it in r["session"]["items"] for o in it["options"])


def test_recorded_vs_live_labels(base):
    s, r = call(base, "/api/comparisons?wait=1", {"brief": V44[0], "sources": ["specialized", "recorded"]})
    es = r["job"]["result"]["entries"]
    assert {e["provenance"] for e in es} == {"live", "recorded"}
    assert all("Recorded" in e["provenance_text"] for e in es if e["provenance"] == "recorded")


def test_external_model_rejects_keys(base):
    s, r = call(base, "/api/external-models", {"name": "x", "endpoint": "http://h/v1", "model": "m", "api_key": "sk-secret"})
    assert s == 400


def test_local_only(base):
    import urllib.request
    req = urllib.request.Request(base + "/api/health", headers={"Host": "evil.example.com"})
    try:
        urllib.request.urlopen(req)
        assert False
    except urllib.error.HTTPError as e:
        assert e.code == 403


def test_material_import_separate(base):
    s, r = call(base, "/api/materials", {"kind": "email", "brand": "Acme", "campaign": "Launch", "name": "x.html", "content": "<table></table>"})
    assert s == 200
    t = call(base, "/api/materials")[1]["tree"]
    assert "Acme" in t and "Launch" in t["Acme"]
    assert (config.HOME / "materials").exists() and not str(config.HOME).startswith(str(config.REPO_ROOT))
    assert "Importing does not train" in r["note"]


def test_openapi_covers_routes(base):
    o = call(base, "/api/openapi.json")[1]
    assert "/api/generate" in o["paths"] and "/api/evaluations" in o["paths"]


def test_no_credentials_in_repo():
    import re, subprocess
    root = config.REPO_ROOT
    out = subprocess.run(["git", "grep", "-nIE", r"(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})"], cwd=root, capture_output=True, text=True).stdout
    assert out.strip() == "", out


def test_external_model_protocol_with_mock_endpoint(base, monkeypatch):
    """Protocol test only: a local stand-in that speaks the OpenAI chat format. It proves the request/response handling and
    that the same validators apply. It says nothing about any real hosted model."""
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    v = V44[4]
    spec = json.loads((config.RECORDED_V20N_VALID44 / f"{v['id']}.json").read_text())

    class M(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            n = int(self.headers["Content-Length"]); self.rfile.read(n)
            self.assert_auth = self.headers.get("Authorization")
            body = json.dumps({"choices": [{"message": {"content": json.dumps(spec)}}], "usage": {"completion_tokens": 50, "prompt_tokens": 10}}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    srv = HTTPServer(("127.0.0.1", 0), M)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("MOCK_KEY_ENV", "not-a-real-key")
    s, r = call(base, "/api/external-models", {"name": "mock", "endpoint": f"http://127.0.0.1:{srv.server_address[1]}/v1", "model": "m", "api_key_env": "MOCK_KEY_ENV"})
    assert s == 200
    s, r = call(base, "/api/comparisons?wait=1", {"brief": v, "sources": ["configured"], "configured": ["mock"]})
    e = r["job"]["result"]["entries"]
    assert len(e) == 1 and e[0]["provenance"] == "configured" and e[0]["technical"]["valid"] is True
    srv.shutdown()
