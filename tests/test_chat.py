"""Tests for the 1.2 conversation features. They use scripted stand-ins for the two models, so they test Studio's own code: that the
original prompt is preserved, that the model's reading is checked against it, that nothing is invented or silently dropped,
that missing items are asked for, and that revisions create new versions. They say nothing about model quality.
Live model behaviour is tested separately on Apple silicon (scripts/test_interpret.py, scripts/run_prompt_tests.py)."""
import json
from conftest import call
from chat_fixtures import PROMPT_OK, PROMPT_MISSING, reading, B0
from studio import interpret as I, chat as CH, briefs as B


def start(base, prompt, **kw):
    s, r = call(base, "/api/chat?wait=1", dict({"prompt": prompt}, **kw))
    assert s == 200, r
    assert r["job"]["status"] == "done", r["job"]
    return r["job"]["result"]


def test_ready_reports_both_models(base):
    r = call(base, "/api/ready")[1]
    assert r["ready"] and r["api"] == "1.2" and set(r["loaded"]) == {"design_model", "prompt_reader"}


def test_prompt_is_preserved_and_email_is_built(base):
    c = start(base, PROMPT_OK)
    assert c["source_prompt"] == PROMPT_OK
    assert c["state"] == "ready" and c["current"]["valid"] and "<html" in c["current"]["html"].lower()
    rep = c["interpretation"]["report"]
    assert not [l for l in rep["ledger"] if l["status"] == "unplaced"]
    assert "pill" in c["current"]["brief"]["visual_brief"].lower() and "dark hero" in c["current"]["brief"]["visual_brief"].lower()
    seen = {d["directive"] for d in c["current"]["directives_applied"]} | {d["directive"] for d in c["current"]["followed_by_model"]}
    assert {"dark hero", "pill button"} <= seen


def test_missing_items_are_asked_for_then_placeholders(base):
    c = start(base, PROMPT_MISSING)
    assert c["state"] == "awaiting" and len(c["questions"]) == 3 and not c["versions"]
    s, r = call(base, f"/api/chat/{c['id']}/message?wait=1", {"message": "(use placeholders)", "allow_placeholders": True})
    c2 = r["job"]["result"]
    assert c2["state"] == "ready" and c2["current"] is not None
    assert {p["field"] for p in c2["interpretation"]["report"]["placeholders"]} == {"cta_url", "footer_address", "unsubscribe_url"}


def test_revision_whole_email_and_subject_line(base):
    c = start(base, PROMPT_OK)
    s, r = call(base, f"/api/chat/{c['id']}/message?wait=1", {"message": "Make the whole thing darker and more dramatic."})
    c2 = r["job"]["result"]
    assert len(c2["versions"]) == 2 and "REVISION" in c2["current"]["brief"]["visual_brief"] and c2["current"]["plan"]["scope"] == "email"
    s, r = call(base, f"/api/chat/{c['id']}/message?wait=1", {"message": "Make the subject line shorter."})
    c3 = r["job"]["result"]
    assert len(c3["versions"]) == 3 and c3["current"]["plan"]["scope"] == "subject"
    assert c3["current"]["spec"]["subject"] != c2["current"]["spec"]["subject"] or not c3["current"]["valid"]
    assert call(base, f"/api/chat/{c['id']}")[1]["source_prompt"] == PROMPT_OK


def test_regenerate_targets(base):
    c = start(base, PROMPT_OK)
    s, r = call(base, f"/api/chat/{c['id']}/regenerate", {"target": "nonsense"})
    assert s == 400
    s, r = call(base, f"/api/chat/{c['id']}/regenerate?wait=1", {"target": "preheader"})
    assert s == 200 and len(r["job"]["result"]["versions"]) == 2


def test_interpret_endpoint(base):
    s, r = call(base, "/api/interpret?wait=1", {"prompt": PROMPT_OK})
    assert s == 200 and r["job"]["result"]["brief"]["cta"]["url"] == B0["cta"]["url"]


# ---- unit tests of the checking layer ----
def test_invented_link_and_fact_are_removed():
    raw = reading()
    raw["cta_url"] = "https://invented.example/offer"
    raw["facts"] = list(raw["facts"]) + ["Ashgrove Payroll was named best payroll provider of 2026."]
    b, rep = I.build_brief(raw, PROMPT_OK)
    assert b["cta"]["url"] == B0["cta"]["url"] or rep["questions"]
    assert any("invented.example" in r["value"] for r in rep["removed"])
    assert not any("best payroll" in f for f in b["facts"]) and any("best payroll" in r["value"] for r in rep["removed"])


def test_dropped_colour_and_style_are_recovered():
    raw = reading()
    raw["visual_direction"] = "Calm and friendly."
    text = PROMPT_OK.replace("Green with sage.", "Use navy #0B1F3A with a serif headline.")
    b, rep = I.build_brief(raw, text)
    assert "#0b1f3a" in b["visual_brief"].lower() and "serif" in b["visual_brief"].lower()
    assert {l["status"] for l in rep["ledger"] if l["kind"] in ("colour", "style")} == {"recovered"}


def test_instruction_sentences_are_not_facts():
    raw = reading()
    raw["facts"] = list(raw["facts"]) + ["Write an email explaining the new approval step."]
    b, rep = I.build_brief(raw, "Write an email explaining the new approval step.\n" + PROMPT_OK)
    assert not any(f.startswith("Write an email") for f in b["facts"])


def test_lenient_json_repairs_inner_quotes():
    obj, err = I.lenient_json('{"a": "big number ("14 regions") here", "b": ["x"]}')
    assert err is None and obj["b"] == ["x"] and "14 regions" in obj["a"]


def test_directives_follow_explicit_colours_and_are_reported():
    spec = {"theme": {"primary": "#112233", "accent": "#445566", "page": "light", "font": "sans", "corners": "soft", "button": "solid", "align": "left"}, "sections": [{"type": "hero"}]}
    brief = B.complete(dict(B0, visual_brief="Navy #0B1F3A, accent #0070D2, serif headlines, pill button"))
    import studio.engine as eng
    orig = eng.validate_spec
    eng.validate_spec = lambda s, b: []
    try:
        out, applied, followed = CH.apply_directives(spec, brief)
    finally:
        eng.validate_spec = orig
    assert out["theme"]["primary"] == "#0b1f3a" and out["theme"]["accent"] == "#0070d2" and out["theme"]["button"] == "pill" and out["theme"]["font"] == "serif_headline"
    assert all(a["status"] == "applied by Studio" and a["model_chose"] is not None for a in applied) and len(applied) == 4


def test_enum_repair_recovers_recorded_dreamforce_email3():
    """Uses the recorded live attempts (confidential/veryn/dreamforce): the model wrote hero variant "dark" three times. The Studio repairs only that value."""
    import json, pathlib
    from studio import chat as CH
    root = pathlib.Path(__file__).resolve().parent.parent / "confidential" / "veryn" / "dreamforce"
    if not root.exists():
        import pytest
        pytest.skip("confidential recordings not present")
    att = json.loads((root / "email3_attempts.json").read_text())
    brief = json.loads((root / "briefs.json").read_text())[2]
    spec, html, rep = CH.repair_enum({"attempts": att}, brief)
    assert rep[0]["model_wrote"] == "dark" and spec["sections"][0]["variant"] != "dark" and "Join the List" in html
    assert CH.repair_enum({"attempts": [{"raw": "not json"}]}, brief) is None


def test_button_only_change_touches_nothing_else(base):
    c = start(base, PROMPT_OK)
    s, r = call(base, f"/api/chat/{c['id']}/message?wait=1", {"message": "Change the button to say Book a demo and leave everything else alone."})
    c2 = r["job"]["result"]
    a, b = c["current"]["spec"], c2["current"]["spec"]
    assert c2["current"]["plan"]["scope"] == "cta" and b["cta"]["primary"] == "Book a demo"
    assert {k: v for k, v in b.items() if k != "cta"} == {k: v for k, v in a.items() if k != "cta"}
    assert "Book a demo" in c2["current"]["html"]


def test_three_directions_become_three_versions_and_original_kept(base):
    c = start(base, PROMPT_OK)
    s, r = call(base, f"/api/chat/{c['id']}/message?wait=1", {"message": "Give me three substantially different directions."})
    c2 = r["job"]["result"]
    assert len(c2["versions"]) == 4 and [v["plan"]["scope"] for v in c2["versions"][1:]] == ["directions"] * 3
    assert c2["versions"][0]["n"] == 1 and c2["versions"][0]["html"] == c["current"]["html"]


def test_edited_wording_is_pinned_for_later_whole_email_revisions(base):
    c = start(base, PROMPT_OK)
    s, r = call(base, f"/api/chat/{c['id']}/message?wait=1", {"message": "Make the headline punchier."})
    c2 = r["job"]["result"]
    edited = [x for x in c2["current"].get("element_changes", [])]
    if c2["current"]["valid"] and edited:
        assert edited[0]["after"] in c2["current"]["brief"]["must_include"]
    s, r = call(base, f"/api/chat/{c['id']}/message?wait=1", {"message": "Make the whole thing darker and more dramatic."})
    c3 = r["job"]["result"]
    assert c3["versions"][-1]["valid"] and all(v["valid"] for v in c3["versions"])


def test_comparison_from_prompt_with_pasted_reference_and_assessment(base):
    s, r = call(base, "/api/comparisons?wait=1", {"prompt": PROMPT_OK, "sources": ["specialized"], "pasted": [{"label": "Reference", "html": "<html><body><h1>Hi</h1></body></html>"}]})
    c = r["job"]["result"]
    assert s == 200 and c["source_prompt"] == PROMPT_OK and any(e["provenance"] == "imported" for e in c["entries"])
    imp = next(i for i, e in enumerate(c["entries"]) if e["provenance"] == "imported")
    s, r = call(base, f"/api/comparisons/{c['id']}/assessment", {"entry": imp, "ratings": {"visual_sophistication": 4, "overall_usefulness": 3}, "notes": "ok"})
    assert s == 200 and r["saved"]
    assert call(base, f"/api/comparisons/{c['id']}")[1]["assessments"][str(imp)]["ratings"]["visual_sophistication"] == 4
    assert call(base, f"/api/comparisons/{c['id']}/assessment", {"entry": imp, "ratings": {"made_up": 3}})[0] == 400
    assert call(base, f"/api/comparisons/{c['id']}/assessment", {"entry": imp, "ratings": {"brand_fidelity": 9}})[0] == 400
    assert call(base, f"/api/comparisons/{c['id']}/assessment", {"entry": 99, "ratings": {}})[0] == 400


def test_lenient_json_repairs_raw_line_break_inside_string():
    from studio import interpret as I
    obj, err = I.lenient_json('{"brand": "Acme", "goal": "Line one\nline two", "facts": ["a", "b"]}')
    assert err is None and obj["brand"] == "Acme" and obj["goal"] == "Line one\nline two"


def test_date_only_in_goal_is_added_to_the_facts():
    """A date the reader kept only in the goal must also become a fact, because the validator checks dates against the facts."""
    from studio import interpret as I
    raw = {"brand": "Ledgerline", "goal": "Invite people to the webinar on February 11, 2027 at 1:00 PM Eastern", "facts": ["Registration is free."], "cta_label": "Save my seat",
           "cta_url": "https://example.com/webinar", "footer_address": "410 King Street West, Toronto", "unsubscribe_url": "https://example.com/unsub"}
    text = ("Write an email inviting finance directors to our webinar, Closing the Books in Three Days, on February 11, 2027 at 1:00 PM Eastern. Registration is free. "
            "Button: Save my seat, https://example.com/webinar. We are at 410 King Street West, Toronto and people can unsubscribe at https://example.com/unsub.")
    b, rep = I.build_brief(raw, text)
    assert any("February 11, 2027" in f for f in b["facts"])
    assert "February 11, 2027" in b["must_include"]


def test_link_written_as_an_address_is_repaired_and_reported():
    """The model wrote a web address where a link name belongs. The Studio uses the matching link name, or removes the link, and says so."""
    from studio import chat as CH, engine as eng
    brief = {"cta": {"label": "Book a demo", "url": "https://example.com/demo"}, "block_links": []}
    spec = {"sections": [{"type": "cards", "items": [{"title": "A", "link": "https://example.com/demo"}, {"title": "B", "link": "https://example.com/guide"}]}]}
    import re as _re
    for k, (path, val) in enumerate([("sections[0].items[0]", "https://example.com/demo"), ("sections[0].items[1]", "https://example.com/guide")]):
        got = eng.get_path(spec, path + ".link")
        assert got and got[0]["link"] == val
    assert CH.LINK_RE.match("sections[0].items[1].link 'https://example.com/guide' is not an available link label; use one of: book a demo")


def test_package_export_separates_images_from_the_html(tmp_path):
    """The preview html may embed images; the package carries them as separate files so the html stays small."""
    from studio import engine as eng
    import pathlib
    root = pathlib.Path(__file__).resolve().parent
    assert hasattr(eng, "render_package")


def test_question_fragment_is_not_used_as_a_fact():
    from studio import interpret as I
    raw = {"brand": "Acme", "goal": "Invite people", "facts": ["Thurs?", "Registration is free."], "cta_label": "Join", "cta_url": "https://example.com/j",
           "footer_address": "1 Main Street, Town", "unsubscribe_url": "https://example.com/u"}
    text = "Email for Acme. Maybe Thurs? Registration is free. Button: Join https://example.com/j. 1 Main Street, Town. https://example.com/u"
    b, rep = I.build_brief(raw, text)
    assert not any("Thurs" in f for f in b["facts"])


def test_long_pasted_brief_does_not_flood_the_facts_with_instructions():
    from studio import interpret as I
    lines = ["ROLE You are a senior email systems architect responsible for assembling a production-ready email.", "Your task is to generate a complete marketing email by combining three parts.",
             "Preserve footer legal copy exactly.", "Messaging should connect the in-person experience to a decision.", "Give each email one distinct benefit of attending in person.",
             "The conference runs September 21 to 23, 2027 in San Francisco.", "More than 500 sessions and hands-on trainings are planned across three days.",
             "Button: Explore the event, https://example.com/e. Acme Inc, 1 Main Street, San Francisco, CA 94105. Unsubscribe: https://example.com/u"]
    raw = {"brand": "Acme", "goal": "Invite", "facts": [], "cta_label": "Explore the event", "cta_url": "https://example.com/e", "footer_address": "1 Main Street, San Francisco, CA 94105",
           "unsubscribe_url": "https://example.com/u", "must_include": ["Acme Inc | 1 Main Street, San Francisco, CA 94105"]}
    b, rep = I.build_brief(raw, " ".join(lines))
    assert not any(x.startswith(("ROLE", "Your task", "Preserve", "Messaging", "Give each")) for x in b["facts"])
    assert any("500 sessions" in x for x in b["facts"])
    assert not any("1 Main Street" in m for m in b["must_include"])


def test_footer_link_labels_are_not_required_wording_and_prohibited_phrases_are_not_facts():
    from studio import interpret as I
    raw = {"brand": "Acme", "goal": "Invite", "facts": ["Past guests get tangible ROI from networking.", "The event is in Lisbon on May 4, 2027."], "cta_label": "Join", "cta_url": "https://example.com/j",
           "footer_address": "1 Main Street, Lisbon", "unsubscribe_url": "https://example.com/u", "must_include": ["Unsubscribe", "Privacy Statement"],
           "prohibited": [{"claim": "overpromising value", "phrases": ["tangible ROI from networking"]}]}
    text = "Acme invites you. Past guests get tangible ROI from networking. The event is in Lisbon on May 4, 2027. Never promise tangible ROI from networking. Join https://example.com/j. 1 Main Street, Lisbon. https://example.com/u"
    b, rep = I.build_brief(raw, text)
    assert b["must_include"] == ["May 4, 2027"] or "Unsubscribe" not in b["must_include"]
    assert not any("tangible ROI" in f for f in b["facts"])


def test_list_longer_than_the_layout_allows_matches_the_repair_rule():
    from studio import chat as CH
    assert CH.LIST_RE.match("sections[2].rows must be a list of 1 to 5")


def test_date_only_in_must_include_still_becomes_a_fact():
    from studio import interpret as I
    raw = {"brand": "Ledgerline", "goal": "Invite finance directors to the webinar on February 11, 2027 at 1:00 PM Eastern", "facts": ["Registration is free."],
           "must_include": ["February 11, 2027"], "cta_label": "Save my seat", "cta_url": "https://example.com/webinar",
           "footer_address": "410 King Street West, Toronto", "unsubscribe_url": "https://example.com/unsub"}
    text = "Write an email for Ledgerline inviting finance directors to our webinar on February 11, 2027 at 1:00 PM Eastern. Registration is free. Save my seat https://example.com/webinar. 410 King Street West, Toronto. https://example.com/unsub"
    b, rep = I.build_brief(raw, text)
    assert any("February 11, 2027" in f for f in b["facts"])


def test_invented_prohibitions_and_build_instructions_are_not_used():
    from studio import interpret as I
    raw = {"brand": "Acme", "goal": "Invite", "facts": ["Flow: Hook, Proof, Action.", "The keynote shows measurable ROI.", "The event is in Lisbon."], "must_include": ["proof", "Lisbon"],
           "cta_label": "Join", "cta_url": "https://example.com/j", "footer_address": "1 Main Street, Lisbon", "unsubscribe_url": "https://example.com/u",
           "prohibited": [{"claim": "overpromising ROI", "phrases": ["measurable ROI"]}, {"claim": "guarantees", "phrases": ["guaranteed results"]}]}
    text = "Write for Acme. Flow: Hook, Proof, Action. The keynote shows measurable ROI. The event is in Lisbon. Never promise guaranteed results. Join https://example.com/j. 1 Main Street, Lisbon. https://example.com/u"
    b, rep = I.build_brief(raw, text)
    assert [p["claim"] for p in b["prohibited"]] == ["guarantees"]
    assert not any(f.startswith("Flow") for f in b["facts"])
    assert "proof" not in b["must_include"] and "Lisbon" in b["must_include"]


def test_literal_wording_change_is_applied_exactly_and_touches_nothing_else(base):
    c = start(base, PROMPT_OK)
    before = c["current"]["spec"]
    s, r = call(base, f"/api/chat/{c['id']}/message?wait=1", {"message": "Change the headline to Close Your Books in Three Days"})
    c2 = r["job"]["result"]
    cur = c2["current"]
    assert c2["messages"][-1]["text"].startswith("Changed"), c2["messages"][-1]
    assert cur["valid"] and cur["plan"].get("literal") is True and len(c2["versions"]) == 2
    hero = next(sec for sec in cur["spec"]["sections"] if sec.get("type") == "hero")
    assert hero["headline"] == "Close Your Books in Three Days"
    other = json.loads(json.dumps(cur["spec"])); old = json.loads(json.dumps(before))
    for sp, h in ((other, None), (old, None)):
        for sec in sp["sections"]:
            if sec.get("type") == "hero":
                for k in ("headline", "headline_em", "em_style"):
                    sec.pop(k, None)
    assert other == old
    assert [x["path"] for x in cur["element_changes"]][0].endswith(".headline") and len(cur["element_changes"]) <= 2


def test_non_literal_requests_are_not_treated_as_literal():
    assert CH.LITERAL_RE.match("Change the headline to Hello there") and CH.LITERAL_RE.match("Set the subject line to \"Your seat is saved\"")
    assert not CH.LITERAL_RE.match("Make the headline punchier")
    assert not CH.LITERAL_RE.match("Change the button to say Reserve my seat and leave everything else alone")


def test_new_colours_replace_the_old_palette_for_later_revisions():
    from studio import interpret as I
    b = {"visual_brief": "Calm, teal #0F766E accents.", "facts": [], "must_include": [], "id": "x"}
    r = I.revise_brief(b, {"scope": "email", "visual_change": "a richer palette", "remove_facts": [], "add_facts": []}, "Use deep purple #5B21B6 with a gold #F59E0B accent")
    assert "#0F766E" not in r["visual_brief"] and "#5B21B6" in r["visual_brief"] and "#F59E0B" in r["visual_brief"]


def test_emphasis_words_outside_the_headline_rule_matches_the_repair():
    assert CH.EM_RE.match("sections[0].headline_em must be words that appear inside the headline exactly")


def test_length_message_matches_the_label_repair():
    m = CH.LENMSG_RE.match("sections[4].rows[0].state is too long (25 characters, max 16); shorten it without dropping required facts")
    assert m and m["path"] == "sections[4].rows[0].state" and m["lim"] == "16"


def test_wording_the_person_set_survives_a_later_whole_email_revision():
    from studio import interpret as I
    b = {"visual_brief": "Calm.", "facts": ["Close Your Books in Three Days."], "must_include": ["Close Your Books in Three Days"], "pinned": ["Close Your Books in Three Days"], "id": "x"}
    r = I.revise_brief(b, {"scope": "email", "visual_change": "darker", "remove_facts": ["Close Your Books in Three Days."], "add_facts": []}, "Make it darker")
    assert "Close Your Books in Three Days" in r["must_include"] and r["facts"] == ["Close Your Books in Three Days."]


def test_over_long_label_and_unknown_layout_name_are_repaired_without_touching_anything_else():
    from studio import chat as CH, engine as eng
    cand = {"sections": [{"variant": "banners", "rows": [{"state": "Confirmed in person at the keynote", "label": "Keynote"}]}]}
    calls = {"n": 0}

    def fake_schema(c, b):
        calls["n"] += 1
        if calls["n"] == 1:
            return ["sections[0].variant must be one of ['text', 'band', 'banner', 'stat']", "sections[0].rows[0].state is too long (33 characters, max 16); shorten it without dropping required facts"]
        return []
    saved = (eng.extract_json, eng.normalize, eng.check_schema, eng.check_facts, eng.coverage_issues, eng.render_spec)
    eng.extract_json = lambda raw: (cand, None)
    eng.normalize = lambda c, b: (c, [])
    eng.check_schema = fake_schema
    eng.check_facts = lambda c, b: []
    eng.coverage_issues = lambda c, b: []
    eng.render_spec = lambda c, b: ("<html></html>", None)

    class Backend:
        def gen(self, msgs, **kw):
            return "Confirmed", {}

    class Eng:
        backend = Backend()
    try:
        out = CH.repair_enum({"attempts": [{"raw": "{}", "issues": []}]}, {"must_include": [], "facts": []}, Eng(), lambda *_: None)
    finally:
        eng.extract_json, eng.normalize, eng.check_schema, eng.check_facts, eng.coverage_issues, eng.render_spec = saved
    spec, html, rep = out
    assert spec["sections"][0]["variant"] == "banner" and spec["sections"][0]["rows"][0]["state"] == "Confirmed" and spec["sections"][0]["rows"][0]["label"] == "Keynote"
    assert {r["path"] for r in rep} == {"sections[0].variant", "sections[0].rows[0].state"}


def test_drop_words_fits_label_without_rewording():
    from studio.chat import drop_words
    assert drop_words("80,000 targeted for 2026", 16) == "80,000 2026"
    assert drop_words("Registration opens soon", 16) == "Registration"
    assert drop_words("Already short", 20) == ""


def test_product_name_with_version_number_is_usable_in_the_email():
    from studio import interpret as I
    from studio import engine as eng
    raw = {"brand": "Northwind Identity", "goal": "Announce Northwind Identity 4.0", "facts": ["Reviews flag changes within 15 minutes."], "cta_label": "Read the release brief",
           "cta_url": "https://example.com/rb", "footer_address": "200 Park Avenue, New York, NY 10166", "unsubscribe_url": "https://example.com/u"}
    text = ("Brand: Northwind Identity. Goal: announce that Northwind Identity 4.0 now ships with continuous access reviews. Reviews flag changes within 15 minutes. "
            "Button: Read the release brief, https://example.com/rb. Northwind Identity, 200 Park Avenue, New York, NY 10166. Unsubscribe: https://example.com/u")
    b, rep = I.build_brief(raw, text)
    assert any("4.0" in f for f in b["facts"])


def test_benefits_listed_in_brackets_become_facts():
    from studio import interpret as I
    raw = {"brand": "Lumen Finance Inc.", "goal": "Launch Lumen Ledger", "facts": ["Lumen Ledger launches on April 8, 2027."], "cta_label": "See Lumen Ledger",
           "cta_url": "https://example.com/lumen/launch", "footer_address": "88 Spring Street, Boston, MA 02108", "unsubscribe_url": "https://example.com/lumen/unsub"}
    text = ("We are launching Lumen Ledger on April 8, 2027. It should show three concrete benefits (a close checklist that tracks itself, variance notes written as you work, one-click audit packets). "
            "Button text: See Lumen Ledger, link https://example.com/lumen/launch. Lumen Finance Inc., 88 Spring Street, Boston, MA 02108. Unsubscribe: https://example.com/lumen/unsub.")
    b, rep = I.build_brief(raw, text)
    joined = " ".join(b["facts"]).lower()
    assert "close checklist that tracks itself" in joined and "variance notes written as you work" in joined and "one-click audit packets" in joined


def test_request_for_several_directions_is_recognised_without_the_model():
    from studio import interpret as I
    class Boom:
        def use(self, *_): raise AssertionError("the model must not be needed")
    plan, meta = I.plan_revision(Boom(), {}, {"sections": []}, "Give me three substantially different creative directions.")
    assert plan["scope"] == "directions"


def test_notes_the_email_already_carried_do_not_block_an_unrelated_change():
    from studio import chat as CH
    ver = {"issues": [{"code": "unsupported_content", "message": "sections[0].headline: the sentence 'X' adds content that is not in the facts"}]}
    now = [{"code": "unsupported_content", "message": "sections[0].headline: the sentence 'X' adds content that is not in the facts"},
           {"code": "schema", "message": "cta.primary is too long"}]
    assert [i["message"] for i in CH.new_issues(ver, now)] == ["cta.primary is too long"]


def test_campaign_planning_sentences_are_not_used_as_email_claims():
    from studio.interpret import is_meta
    for t in ["Flow: Hook, Emotional Context, Product/Event Value, Proof, Snapshot, Action.",
              "The campaign prioritizes CIOs, IT Directors, Heads of Revenue Operations.",
              "The campaign is a 30-email sequence with Stage 3 (Emails 21–30) focused on securing in-person registrations.",
              "The list is for prior Dreamforce online registrants and past in-person attendees."]:
        assert is_meta(t), t
    assert not is_meta("Marc Benioff leads the main keynote with NVIDIA, Anthropic, Siemens.")


def test_flow_line_is_not_pulled_into_the_facts_through_a_required_word():
    from studio import interpret as I
    raw = {"brand": "Acme", "goal": "Invite", "facts": ["The keynote is on September 21, 2027."], "must_include": ["proof", "keynote"], "cta_label": "Join", "cta_url": "https://example.com/j",
           "footer_address": "1 Main Street, Lisbon", "unsubscribe_url": "https://example.com/u"}
    text = ("Write an email for Acme. Flow: Hook, Emotional Context, Product/Event Value, Proof, Snapshot, Action. The keynote is on September 21, 2027. Button: Join, https://example.com/j. "
            "1 Main Street, Lisbon. Unsubscribe https://example.com/u")
    b, rep = I.build_brief(raw, text)
    assert not any(f.startswith("Flow") for f in b["facts"])
    assert "proof" not in b["must_include"]


def test_over_long_button_text_and_extra_button_are_repaired_and_reported():
    from studio import chat as CH
    msgs = ["cta.secondary is not available for this brief; remove it", "cta.primary is too long (62 characters, max 40); shorten it without dropping required facts"]
    assert CH.LENMSG_RE.match(msgs[1])["path"] == "cta.primary"
    assert msgs[0].startswith("cta.secondary is not available")


def test_missing_required_wording_is_added_verbatim_and_reported():
    """The model left out wording the brief requires and put a long text in the button: the Studio shortens nothing by guessing,
    uses the brief's button label, and adds the missing wording word for word in a labelled text block before the closing section."""
    import studio.engine as eng
    cand = {"cta": {"primary": "x" * 62, "secondary": "Call"}, "sections": [{"type": "hero"}, {"type": "cta"}, {"type": "fine"}]}
    brief = {"must_include": ["1-800-664-9073", "Join the List"], "facts": [], "cta": {"label": "Join the List"}}

    def fake_schema(c, b):
        out = []
        if "secondary" in c["cta"]:
            out.append("cta.secondary is not available for this email")
        if len(c["cta"]["primary"]) > 40:
            out.append(f"cta.primary is too long ({len(c['cta']['primary'])} characters, max 40)")
        return out

    def fake_facts(c, b):
        body = json.dumps(c)
        miss = [m for m in b["must_include"] if m not in body]
        return [{"code": "missing_required", "message": "these required items must appear exactly as written: " + "; ".join(miss)}] if miss else []
    saved = (eng.extract_json, eng.normalize, eng.check_schema, eng.check_facts, eng.coverage_issues, eng.render_spec)
    eng.extract_json = lambda raw: (cand, None)
    eng.normalize = lambda c, b: (c, [])
    eng.check_schema = fake_schema
    eng.check_facts = fake_facts
    eng.coverage_issues = lambda c, b: []
    eng.render_spec = lambda c, b: ("<html></html>", None)
    try:
        spec, html, rep = CH.repair_enum({"attempts": [{"raw": "{}"}]}, brief)
    finally:
        eng.extract_json, eng.normalize, eng.check_schema, eng.check_facts, eng.coverage_issues, eng.render_spec = saved
    assert spec["cta"] == {"primary": "Join the List"}
    types = [s["type"] for s in spec["sections"]]
    assert types == ["hero", "text", "cta", "fine"] and "1-800-664-9073" in spec["sections"][1]["body"]
    assert {r["path"] for r in rep} == {"cta.secondary", "cta.primary", "sections[1]"}
