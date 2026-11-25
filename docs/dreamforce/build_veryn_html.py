"""Rebuilds the three Veryn workflow emails from James's delivered HTML (Dreamforce Campaign #1, emails 1 to 3).
Text, colours, font sizes, padding and module order are copied from the delivered files. Outlook conditional comments,
hidden preheader padding and mobile media queries are left out because they do not change the desktop rendering."""
LOGO = "https://storage.googleapis.com/veryn-sprint.firebasestorage.app/brands/0f37e78c-29f8-41e0-abbe-ca69a26a7549/uploaded-logo-1792618538381.png"
IMG = "https://storage.googleapis.com/veryn-sprint.firebasestorage.app/campaigns/e4edc15d-e4e7-46b3-996e-eaa89664859c/steps/"
A = "font-family:Arial,Helvetica,sans-serif;"
G = "#6E7879"
def td(bg, pad, inner, align="center"): return f'<tr><td align="{align}" style="background:{bg};padding:{pad};">{inner}</td></tr>'
def p(t, size=16, color=G, lh="1.6", pad="0", align="left", bold=False, extra=""):
    return f'<div style="{A}font-size:{size}px;line-height:{lh};color:{color};padding:{pad};text-align:{align};{"font-weight:bold;" if bold else ""}{extra}">{t}</div>'
def img(path, w=540, alt=""): return f'<img src="{IMG}{path}" width="{w}" alt="{alt}" style="display:block;width:100%;max-width:{w}px;height:auto;border:0;">'
def logo(): return f'<div style="padding:0 0 28px 0;text-align:left;"><img src="{LOGO}" width="160" alt="Salesforce logo" style="display:block;width:160px;height:auto;border:0;"></div>'
def btn(label, size=16, pad="14px 32px", r=5, outline=False):
    st = f"background:#fff;border:2px solid #0070D2;color:#0070D2;" if outline else "background:#0070D2;color:#fff;"
    return f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 auto;"><tr><td style="border-radius:{r}px;"><a href="#" style="display:inline-block;{A}font-size:{size}px;font-weight:bold;{st}text-decoration:none;padding:{pad};border-radius:{r}px;">{label}</a></td></tr></table>'
def bullets(items, size=16, lh="1.6", gap=10): return "".join(p("&bull;&nbsp;&nbsp;"+i, size, G, lh, f"0 0 {gap}px 0") for i in items)
def foot(lines, links, bg="#FAFAFA", pad="30px"):
    inner = "".join(p(l, 12, "#8A9394", "1.6", "0 0 10px 0", "center") for l in lines)
    inner += p(" | ".join(f'<a href="#" style="color:#0070D2;text-decoration:underline;">{l}</a>' for l in links), 12, "#0070D2", "1.6", "0", "center")
    return td(bg, f"{pad} 30px", inner) .replace("<td ", '<td ', 1)
def page(title, rows): return f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{title}</title><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0;padding:0;background:#fff;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center"><table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:600px;max-width:600px;background:#fff;">{"".join(rows)}</table></td></tr></table></body></html>'
SNAP = lambda bg, size=22: td(bg, "36px 30px", p("Dreamforce 2027", size, "#000", "1.3", "0 0 10px 0", "center", True) + p("September 21&ndash;23, 2027", 15, G, "1.5", "0 0 6px 0", "center") + p("San Francisco and Salesforce+", 15, G, "1.5", "0", "center"))

# Email 1: Opener
e1 = [
 td("#fff", "36px 30px 10px 30px", logo() + p("Some Decisions Aren't Made From A Screen", 32, "#000", "1.2", "0 0 16px 0", "center", True) +
    p("Dreamforce 2027 returns to San Francisco, where your next platform move gets resolved in the room, not on a stream.", 16, G, "1.55", "0 10px 24px 10px", "center") +
    f'<div style="padding:0 0 28px 0;">{btn("Explore Dreamforce 2027", 15, "13px 30px")}</div>' + img("53260fb7-0a9b-45e4-88a1-09ba3e077d4d/933055c2-7822-429d-9bea-7a4a045d9466.png", 540, "Marc Benioff presenting at the Dreamforce main keynote")),
 td("#fff", "40px 30px", p("Dreamforce is back. Every year, the industry's sharpest minds convene in San Francisco to decide what's next for AI, data, and the agentic enterprise. Dreamforce 2027 lands September 21 to 23, and the question you're working through right now &mdash; where an AI agent fits in your stack, how your teams hand off work, what trusted context actually requires &mdash; gets resolved here first.")),
 td("#F6F2FB", "40px 30px", p("Every role finds its answer at Dreamforce.", 22, "#000", "1.3", "0 0 16px 0", "left", True) +
    bullets(["CIOs and IT Directors map where Agentforce and AIforce fit the stack and prove the ROI path.", "CRM Directors and Platform Owners get hands-on with Data 360 and see what trusted context solves that integration workarounds never could.", "RevOps leaders validate the exact marketing-to-sales-to-service handoff Slack is built to orchestrate."], 15) +
    p("This is where the decision in front of you moves forward. Not where it's described to you secondhand.", 15, G, "1.6", "14px 0 24px 0") + img("aeb916fa-2357-418b-9067-28c117185a98/59fd1d45-935b-4010-9be1-172779ebc147.png", 540, "Agentforce keynote presentation on stage")),
 td("#EEF4FF", "36px 30px", p("Marc Benioff leads the main keynote alongside leaders from NVIDIA, Anthropic, and Siemens. The ecosystem that showed up last year spanned 500+ sessions, hands-on trainings, and role-specific collections built for exactly these decisions. The caliber of the room is the reason the decision moves faster in it.", 15)),
 SNAP("#FEF0F3"),
 td("#fff", "40px 30px", f'<div style="padding:0 0 16px 0;">{btn("Explore Dreamforce 2027")}</div>' + p("Join the list now for the lowest price and priority hotel booking.", 13, G, "1.5", "0", "center")),
 td("#DEF9F3", "24px 30px", p("The earlier you join, the sooner you know what's next.", 14, G, "1.5", "0", "center")),
 foot(["Salesforce, Inc. | The Landmark @ One Market Street, Suite 300, San Francisco, CA 94105", "Questions? Contact Support: 1-800-664-9073", "You're receiving this email because you've engaged with Salesforce or Dreamforce."], ["Unsubscribe", "Update Preferences", "Privacy Statement"]),
]
# Email 2: Deep dive
e2 = [
 td("#EEF4FF", "40px 30px 36px 30px", logo() + '<div style="padding:0 0 12px 0;text-align:center;"><span style="display:inline-block;background:#0070D2;border-radius:4px;padding:6px 14px;' + A + 'font-size:12px;font-weight:bold;color:#fff;letter-spacing:1px;text-transform:uppercase;">Announcement</span></div>' +
    p("One Keynote Answers Your Agentforce ROI Question", 30, "#000", "1.25", "0 0 14px 0", "center", True) + p("The Agentforce Keynote returns to Dreamforce &mdash; see the full build, live.", 16, G, "1.5", "0 0 28px 0", "center") + img("844f74da-25ce-46a9-b789-3c6e5fcd35d0/d7ed1036-f583-4a36-9ab7-c5d9a0e10913.png", 540, "Agentforce Keynote on stage at Dreamforce")),
 td("#fff", "36px 30px", p("You're not evaluating Agentforce in theory anymore. You're deciding where it fits in your stack, and what it takes to move from pilot to production. Dreamforce is where that decision gets resolved &mdash; and the Agentforce Keynote is built for exactly this question.", 16, G, "1.6", "0", "center")),
 td("#F6F2FB", "40px 30px", p("Agentforce Keynote: From Fast Start to Real ROI.", 24, "#000", "1.3", "0 0 16px 0", "left", True) +
    p("This session walks through how Agentforce customers get started fast with out-of-the-box agents, then customize them for the outcomes your business actually needs &mdash; grounded in real customer context and data that drives measurable ROI.", 16, G, "1.6", "0 0 16px 0") +
    p("For an IT Director weighing stack placement, this is the session that turns &quot;pilot&quot; into &quot;proof&quot;:", 16, G, "1.6", "0 0 12px 0") +
    bullets(["See the exact path from out-of-the-box agent to customized, production-ready deployment.", "Watch how real customer context gets built into the agent, not bolted on after.", "Walk away with the ROI framework other IT leaders are using to justify the build."]) +
    '<div style="padding:14px 0 24px 0;">' + img("62a34708-5e74-4995-b8c3-8117511a709e/5766902a-6100-47bd-92b3-f9f6dda1e740.png", 540, "Hands-on training at Dreamforce exhibition floor") + '</div>' +
    p("Streaming the keynote gets you the story. Being in the room gets you the people who built it &mdash; in the hands-on trainings and Partner Lounge sessions that follow, where your team can test agent configurations directly with the product teams behind them. That exchange doesn't happen through a screen.")),
 td("#EEF4FF", "32px 30px", p("This keynote sits inside a floor built for exactly this kind of work &mdash; live customer walkthroughs, hands-on labs, and direct access to the teams building Agentforce. It's part of a 500+ session lineup, but this is the one built for your decision.", 15, G, "1.6", "0", "center")),
 SNAP("#DEF9F3", 20),
 td("#fff", "40px 30px", btn("See What's Planned") + p("Join the list now and move first when the full Agentforce lineup goes live.", 13, G, "1.5", "16px 0 0 0", "center")),
 td("#FEF0F3", "36px 30px", p("Join the list today and lock in the lowest price, priority hotel booking, and first word on every announcement before anyone else.", 15, G, "1.6", "0 0 20px 0", "center") + btn("Join the List", 15, "12px 28px", 6, True)),
 foot(["Salesforce, Inc. | San Francisco, CA", "Questions? Contact Salesforce Support: 1-800-664-9073", "Dreamforce is a Salesforce event."], ["Unsubscribe", "Privacy Policy", "Manage Preferences"], pad="32px"),
]
# Email 3: Close
e3 = [
 td("#000", "40px 30px 36px 30px", logo() + p("Lock In the Lowest Dreamforce 2027 Price", 32, "#fff", "38px", "0 0 16px 0", "center", True) + p("Join the list now, before price, hotel priority, and first access close.", 16, "#C8CED0", "24px", "0 10px 32px 10px", "center") + btn("Join the List")),
 td("#000", "0", img("02a1302f-d90d-43b7-aef3-e95ff63a6746/102bcba4-5207-4865-b00b-dbc4b7f79231.png", 600, "Marc Benioff presenting the Main Keynote, Dreamforce 2026")),
 td("#fff", "40px 30px", p("Dreamforce 2027 returns to San Francisco September 21&ndash;23, and the list you join now decides what you pay, where you stay, and what you hear first. For IT Directors still mapping where your next AI agent fits into the stack, this is where that decision gets resolved. In person, not on a stream.", 16, G, "25px", "0", "center")),
 td("#F6F2FB", "40px 30px", p("Every stage at Dreamforce puts a pillar directly on the problem you're already solving. AIforce shows how humans and agents work side by side. Agentforce proves what real ROI looks like once agents move past pilot. Data 360 shows how trusted context becomes your advantage. None of that gets decided from a browser tab. It gets decided in the room, next to the architects building it.", 16, G, "25px", "0 0 20px 0", "center") +
    p("Join now and you lock in:", 16, G, "25px", "0 0 16px 0") + bullets(["The lowest registration price available", "Priority access to Dreamforce hotels", "First notice on every major announcement"], 16, "26px", 6) + '<div style="padding-top:22px;">' + img("524c7d17-1e24-4071-8a5b-31e656d0ec32/b74cf464-3f79-4d00-8507-c4e8342f1773.png", 540, "AIforce Keynote") + '</div>'),
 td("#fff", "40px 30px", p("Marc Benioff opens the Main Keynote with leaders from NVIDIA, Anthropic, and Siemens. AIforce, Agentforce, Data 360, and Slack each take their own keynote stage. That's the lineup the list unlocks first access to, and it's the lineup you act on by joining now.", 16, G, "25px", "0", "center")),
 SNAP("#EEF4FF"),
 td("#fff", "44px 30px", btn("Join the List") + p("Secure the lowest price before registration opens.", 13, "#8A9394", "19px", "16px 10px 0 10px", "center")),
 td("#FAFAFA", "28px 30px", p("The earliest to join get the lowest price, the best hotels, and the first word on 2027. Everyone else gets what's left.", 14, G, "21px", "0", "center")),
 foot(["Salesforce, Inc.", "415 Mission Street, San Francisco, CA 94105", "Questions? Contact Salesforce Support | 1-800-664-9073", "&copy; 2026 Salesforce, Inc. All rights reserved."], ["Unsubscribe", "Manage Preferences", "Privacy Statement"], bg="#fff", pad="36px"),
]
for n, (t, r) in enumerate([("Some Decisions Aren't Made From A Screen", e1), ("One Keynote Answers Your Agentforce ROI Question", e2), ("Lock In the Lowest Dreamforce 2027 Price", e3)], 1):
    open(f"veryn_{n}.html", "w").write(page(t, r))
print("ok")
