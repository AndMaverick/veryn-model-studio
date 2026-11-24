"""Round 3 data: restyled siblings of ft_v2 TRAIN examples. Same facts and copy, new visual brief and a spec whose theme/hero/section choices
follow that brief. Teaches design choices driven by the visual brief. Benchmark briefs are never used. Writes ds_restyle.py."""
import json, pathlib, copy, random, collections
HERE = pathlib.Path(__file__).resolve().parent
d = json.load(open(HERE.parent / "data/ft_v2/examples.json"))
train = [e for e in d if e["split"] == "train"]
LEAKY = {"tn12","ta01","te02","te05","te06","te11","te14","te20","tax1","tax2","tax3","trx1","tex2","tpx4","trv3"}
# recipe: theme overrides, hero (variant, bg), palettes (primary, accent, name1, name2), brief phrasings
R = {
 "cinema": dict(th=dict(page="dark", corners="square", button="solid", density="comfortable", font="sans"), hero=("band", "dark"),
   pal=[("#0a0a0a", "#2563eb", "Black #0a0a0a with electric blue #2563eb"), ("#111827", "#38bdf8", "Near-black #111827 with sky blue #38bdf8"), ("#0f0f10", "#f59e0b", "Black #0f0f10 with amber #f59e0b")],
   txt=["{p}. Dark page, sharp square corners, dramatic and confident.", "{p}. Dark mode throughout, square corners, strong contrast.", "{p}. Night-time feel on a dark page, hard edges, no soft shapes."]),
 "pill": dict(th=dict(page="cool", corners="round", button="pill", density="comfortable", font="sans"), hero=("banner", "primary"),
   pal=[("#7c3aed", "#f472b6", "Violet #7c3aed with pink #f472b6"), ("#0ea5e9", "#facc15", "Bright blue #0ea5e9 with yellow #facc15"), ("#16a34a", "#fb923c", "Green #16a34a with orange #fb923c")],
   txt=["{p}. Friendly and playful: very round corners and pill-shaped buttons.", "{p}. Rounded everything, pill buttons, upbeat and bright.", "{p}. Soft bubbly shapes, pill button, cheerful."]),
 "editorial": dict(th=dict(page="warm", corners="square", button="solid", density="airy", font="editorial"), hero=("text", None),
   pal=[("#7f1d1d", "#d4a373", "Oxblood #7f1d1d with tan #d4a373"), ("#1c1917", "#a16207", "Ink #1c1917 with ochre #a16207"), ("#14532d", "#d6c7a1", "Forest #14532d with cream #d6c7a1")],
   txt=["{p}. Editorial serif type on a warm page, square corners, magazine feel.", "{p}. Serif headlines, warm paper background, generous space, literary.", "{p}. Classic serif look like a printed journal, square edges, calm."]),
 "mono": dict(th=dict(page="dark", corners="square", button="outline", density="compact", font="sans"), hero=("minimal", None),
   pal=[("#052e16", "#22c55e", "Black and deep green #052e16 with terminal green #22c55e"), ("#0c0a09", "#e5e5e5", "Charcoal #0c0a09 with light gray #e5e5e5"), ("#082f49", "#67e8f9", "Dark teal #082f49 with cyan #67e8f9")],
   txt=["{p}. Developer terminal feel: dark page, square corners, outline button, compact spacing.", "{p}. Technical and dense, dark, hard corners, outlined button.", "{p}. Hacker-console look, dark background, square edges, outline-style button."]),
 "band": dict(th=dict(page="light", corners="soft", button="solid", density="airy", font="sans"), hero=("band", "primary"),
   pal=[("#1d4ed8", "#fbbf24", "Strong blue #1d4ed8 with gold #fbbf24"), ("#be123c", "#fde68a", "Crimson #be123c with pale gold #fde68a"), ("#0f766e", "#fcd34d", "Teal #0f766e with yellow #fcd34d")],
   txt=["{p}. Bold colored header band, round corners, airy spacing, high energy.", "{p}. Big color block at the top, rounded shapes, lots of white space.", "{p}. Confident saturated header, round corners, spacious."]),
 "softpill": dict(th=dict(page="light", corners="soft", button="pill", density="comfortable", font="sans"), hero=("banner", "tint"),
   pal=[("#0369a1", "#fde047", "Sky blue #0369a1 with yellow #fde047"), ("#6d28d9", "#fbcfe8", "Purple #6d28d9 with pale pink #fbcfe8"), ("#047857", "#fed7aa", "Emerald #047857 with peach #fed7aa")],
   txt=["{p}. Friendly, with a pill-shaped button and gentle corners.", "{p}. Approachable look, pill button, soft shapes."]),
 "center": dict(th=dict(page="light", corners="soft", button="pill", density="airy", font="sans", align="center"), hero=("minimal", None),
   pal=[("#334155", "#f97316", "Slate #334155 with orange #f97316"), ("#4338ca", "#a5b4fc", "Indigo #4338ca with periwinkle #a5b4fc"), ("#0f172a", "#2dd4bf", "Navy #0f172a with mint #2dd4bf")],
   txt=["{p}. Centered, minimal, pill button, lots of breathing room.", "{p}. Clean centered layout, single focus, pill-shaped call to action.", "{p}. Quiet centered design, spacious, soft corners, pill button."]),
 "warm": dict(th=dict(page="warm", corners="soft", button="solid", density="comfortable", font="sans"), hero=("banner", "tint"),
   pal=[("#c2410c", "#fcd34d", "Terracotta #c2410c with sunny yellow #fcd34d"), ("#9d174d", "#fdba74", "Berry #9d174d with peach #fdba74"), ("#854d0e", "#86efac", "Brown #854d0e with soft green #86efac")],
   txt=["{p}. Warm, welcoming and human: round corners on a warm page.", "{p}. Cozy and friendly, rounded cards, warm background.", "{p}. Approachable warm palette, round shapes, gentle."]),
 "calm": dict(th=dict(page="cool", corners="square", button="outline", density="airy", font="sans"), hero=("text", None),
   pal=[("#1e3a8a", "#93c5fd", "Navy #1e3a8a with light blue #93c5fd"), ("#3f3f46", "#a1a1aa", "Graphite #3f3f46 with silver #a1a1aa"), ("#155e75", "#a5f3fc", "Deep cyan #155e75 with ice #a5f3fc")],
   txt=["{p}. Restrained and calm: square corners, outline button, cool page, spacious.", "{p}. Sober professional look, hard edges, outlined button.", "{p}. Understated and serious, square corners, outline-style call to action."]),
}
MOOD = {"softpill":["Friendly but not childish.","Easygoing and clear, one friendly button.","Approachable and simple, light touch."],'cinema': ['Cinematic and moody, premium feel but email-safe.', 'Dramatic night-time mood, high contrast.', 'Premium, theatrical, a little dark.'], 'pill': ['Friendly and playful, but the layout stays simple.', 'Upbeat and approachable, not childish.', 'Fun and bright, easy to scan.'], 'editorial': ['Editorial feel with serif headings, restrained.', 'Literary and calm, like a printed journal.', 'Conservative, serif headings, generous space.'], 'mono': ['Technical and developer-oriented, monospace feel where safe.', 'Terminal-like and precise, plain.', 'Dense, engineering mood, no decoration.'], 'band': ['Bold and confident, big color at the top.', 'High energy, strong header, simple below.', 'Loud brand color up front, plain content.'], 'center': ['Minimal, one clear focus, lots of space.', 'Quiet and centered, nothing extra.', 'Clean and spare, single message.'], 'warm': ['Warm and welcoming, human tone.', 'Cozy and friendly, soft feel.', 'Approachable, gentle, personal.'], 'calm': ['Serious and restrained, facts only.', 'Sober, professional, no hype.', 'Understated and formal.']}
order = list(R)
by = collections.defaultdict(list)
for e in sorted(train, key=lambda e: e["id"]): by[e["brief"]["pattern"]].append(e)
out = []
k = 0
for pat, L in sorted(by.items()):
  for e in L:
    if e["id"] in LEAKY: continue
    for j in range(2):
        rname = order[k % len(order)]; k += 1
        r = R[rname]; rng = random.Random(e["id"] + str(j))
        pr, ac, pname = rng.choice(r["pal"])
        e2 = copy.deepcopy(e); e2["id"] = e["id"] + "s" + str(j)
        e2["brief"]["id"] = e2["id"]
        e2["brief"]["visual_brief"] = (rng.choice(r["txt"]).format(p=pname) if rng.random()<0.25 else pname + ". " + rng.choice(MOOD[rname]))
        th = e2["spec"]["theme"]; th["primary"] = pr; th["accent"] = ac; th.update({"surface": "white", "align": "left", **r["th"]})
        secs = e2["spec"]["sections"]
        if secs and secs[0]["type"] == "hero":
            h = secs[0]
            if h.get("variant") != "stat":
                h["variant"] = r["hero"][0]
            h.pop("bg", None)
            if r["hero"][1] and (h["variant"] != "stat" or r["hero"][1] in ("dark", "primary")):
                h["bg"] = r["hero"][1]
            if h["variant"] == "stat" and "bg" not in h and th["page"] != "dark":
                h["bg"] = "primary"
        e2["split"] = "train"; e2["brief"]["split"] = "train"
        out.append(e2)
(HERE / "ds_restyle4.py").write_text("import json\nX9 = json.loads(" + repr(json.dumps(out, ensure_ascii=False)) + ")\n")
print(len(out), collections.Counter(order[i % 8] for i in range(len(out))))
