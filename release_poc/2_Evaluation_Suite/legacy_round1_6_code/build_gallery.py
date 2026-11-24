"""Build the local review gallery: a BLIND review page (anonymized, shuffled per brief, with a rating form) and a TECHNICAL page (briefs, configs, automated results, failures).
Usage: python build_gallery.py --out gallery_v1 --run claude=runs/claude_A2 --run base=experiments/exp012_bench/base_B ... [--seed 11]
Each run directory needs html/, records/ and (for screenshots) shots/ and overflow.json from measure_overflow.py.
The blind page never prints labels. The key is written to UNBLIND_KEY.json, which a reviewer must not open until ratings are exported.
Automated scores shown on the technical page are deterministic checks only; they are not quality ratings and do not establish parity with anything."""
import argparse, json, pathlib, random, shutil, html, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from evaluate_run import load, score, fmt, PATTERNS
ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--run", action="append", required=True); ap.add_argument("--seed", type=int, default=11)
ap.add_argument("--bench", default=None); ap.add_argument("--notes", default="")
a = ap.parse_args()
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
bp = a.bench or [p for p in (HERE / "bench/bench60.json", HERE.parent / "data/benchmark/bench60.json") if p.exists()][0]
bench = {b["id"]: b for b in json.load(open(bp))}
runs = {}
for r in a.run:
    label, path = r.split("=", 1); runs[label] = pathlib.Path(path)
E = html.escape
rng = random.Random(a.seed)
# copy assets under anonymous names
key = {}; ids = sorted(bench)
(out / "blind" / "img").mkdir(parents=True, exist_ok=True); (out / "technical" / "html").mkdir(parents=True, exist_ok=True)
CSS = """:root{--bg:#f6f7f9;--fg:#111827;--mut:#6b7280;--card:#fff;--bd:#e5e7eb;--ac:#2563eb}@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--fg:#e5e7eb;--mut:#9ca3af;--card:#171a21;--bd:#2a2f3a;--ac:#60a5fa}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}main{max-width:1180px;margin:0 auto;padding:24px 16px 80px}
h1{font-size:26px;margin:0 0 6px}h2{font-size:20px;margin:36px 0 10px}h3{font-size:16px;margin:0 0 6px}.mut{color:var(--mut)}.card{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:16px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}img{max-width:100%;border:1px solid var(--bd);border-radius:6px;background:#fff}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{border-bottom:1px solid var(--bd);padding:6px 8px;text-align:left;vertical-align:top}th{color:var(--mut);font-weight:600}
label{display:block;font-size:13px;margin:6px 0 2px}select,input,textarea,button{font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--bd);border-radius:6px;padding:4px 6px}button{cursor:pointer;background:var(--ac);color:#fff;border-color:var(--ac)}
.row{display:flex;gap:10px;flex-wrap:wrap}.pill{display:inline-block;border:1px solid var(--bd);border-radius:99px;padding:1px 9px;font-size:12px;color:var(--mut)}details summary{cursor:pointer;color:var(--ac)}"""
# ---------------- blind page
items = []
for bid in ids:
    cands = [(lab, p) for lab, p in runs.items() if (p / "html" / f"{bid}.html").exists()]
    rng.shuffle(cands); entry = []
    for k, (lab, p) in enumerate(cands):
        tag = "ABCDEFGH"[k]; code = f"{bid}-{tag}"
        for dev in ("desktop", "mobile"):
            src = p / "shots" / f"{bid}__{dev}.png"
            if src.exists(): shutil.copy(src, out / "blind" / "img" / f"{code}__{dev}.png")
        key[code] = lab; entry.append((tag, code))
    items.append((bid, entry))
rubric = [("copy", "Copywriting quality"), ("faith", "Factual faithfulness (check against the facts)"), ("layout", "Layout fits the brief"), ("hier", "Visual hierarchy"), ("soph", "Design sophistication"), ("brand", "Brand and visual-brief fit"), ("mobile", "Mobile screenshot looks right")]
blocks = ""
for bid, entry in items:
    b = bench[bid]
    facts = "".join(f"<li>{E(f)}</li>" for f in b["facts"]); must = ", ".join(E(m) for m in b["must_include"])
    proh = "; ".join(E(p["claim"] + ": " + ", ".join(p["phrases"])) for p in b["prohibited"])
    cards = ""
    for tag, code in entry:
        form = "".join(f'<label>{E(t)} <select data-k="{code}|{k}"><option value="">-</option>' + "".join(f'<option>{i}</option>' for i in range(1, 6)) + "</select></label>" for k, t in rubric)
        form += (f'<label>Acceptable without a redesign? <select data-k="{code}|ok"><option value="">-</option><option>yes</option><option>no</option></select></label>'
                 f'<label>Factual problems or notes<textarea data-k="{code}|note" rows="2" style="width:100%"></textarea></label>')
        cards += (f'<div class="card"><h3>Email {tag}</h3><div class="row"><a href="img/{code}__desktop.png" target="_blank"><img src="img/{code}__desktop.png" width="520" loading="lazy" alt="desktop"></a>'
                  f'<a href="img/{code}__mobile.png" target="_blank"><img src="img/{code}__mobile.png" width="200" loading="lazy" alt="mobile"></a></div>{form}</div>')
    blocks += (f'<section id="{bid}"><h2>{E(b["brand"])} <span class="pill">{E(b["pattern"])}</span></h2><div class="card"><b>Goal:</b> {E(b["goal"])}<br><b>Audience:</b> {E(b["audience"])}<br><b>Tone:</b> {E(b["tone"])}<br>'
               f'<b>Visual brief:</b> {E(b["visual_brief"])}<br><b>Facts:</b><ul>{facts}</ul><b>Must appear:</b> {must}<br><b>Must not claim:</b> {proh}<br>'
               f'<b>CTA:</b> {E(b["cta"]["label"])}' + (f'<br><b>Missing (do not invent):</b> {E(", ".join(b["missing_info"]))}' if b["missing_info"] else "") + f'</div><div class="grid">{cards}</div></section>')
BLIND = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Blind email review</title><style>%%CSS%%</style></head><body><main>
<h1>Blind email review</h1><p class="mut">Each brief shows the same facts and several emails in random order. You do not know which system made which. Rate each email from 1 (poor) to 5 (excellent). Browser screenshots are not Outlook renders: do not rate Outlook compatibility here. Ratings save in this browser; use Export when finished.</p>
<div class="card row"><label>Reviewer name or initials <input id="who"></label><button id="exp">Export ratings (CSV)</button><button id="expj" style="background:var(--card);color:var(--fg)">Export JSON</button><span class="mut" id="cnt"></span></div>%%BLOCKS%%
<script>
const K='blind_review_v1';let S={};try{S=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
document.querySelectorAll('[data-k]').forEach(el=>{const k=el.dataset.k;if(S[k])el.value=S[k];el.addEventListener('change',()=>{S[k]=el.value;try{localStorage.setItem(K,JSON.stringify(S))}catch(e){};cnt()})});
function cnt(){document.getElementById('cnt').textContent=Object.values(S).filter(v=>v).length+' fields filled'}cnt();
function dl(name,txt,type){const b=new Blob([txt],{type});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=name;a.click()}
document.getElementById('exp').onclick=()=>{const rows=[['reviewer','email_code','field','value']];const w=document.getElementById('who').value;for(const [k,v] of Object.entries(S)){if(!v)continue;const [c,f]=k.split('|');rows.push([w,c,f,String(v).replace(/"/g,'""')])}dl('blind_ratings.csv',rows.map(r=>r.map(x=>'"'+x+'"').join(',')).join('\\n'),'text/csv')};
document.getElementById('expj').onclick=()=>dl('blind_ratings.json',JSON.stringify({reviewer:document.getElementById('who').value,ratings:S},null,1),'application/json');
</script></main></body></html>"""
blind = BLIND.replace("%%CSS%%", CSS).replace("%%BLOCKS%%", blocks)
(out / "blind" / "index.html").write_text(blind)
json.dump(key, open(out / "UNBLIND_KEY.json", "w"), indent=1)
# ---------------- technical page
res = {lab: score(*load(p)) for lab, p in runs.items()}
tech = f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Technical summary</title><style>{CSS}</style></head><body><main><h1>Technical summary</h1>"
tech += "<p class='mut'>Deterministic checks only. These are not quality ratings. First-attempt figures use no retry feedback. Intervals are Wilson 95% and are wide at these sample sizes (10 per pattern, 60 overall).</p>" + (f"<p>{E(a.notes)}</p>" if a.notes else "")
for lab, (sc, fails) in res.items():
    tech += f"<h2>{E(lab)}</h2><table><tr><th>group</th><th>n</th><th>valid first</th><th>faithful first</th><th>final ok</th><th>pattern first</th><th>no mobile overflow</th><th>loops</th><th>s/brief</th><th>attempts</th></tr>"
    for g in PATTERNS + ["ALL"]:
        if g not in sc: continue
        m = sc[g]; n = m["n"]
        ov = fmt(m["no_overflow"], m["overflow_checked"]) if "no_overflow" in m else "not measured"
        tech += f"<tr><td>{g}</td><td>{n}</td><td>{fmt(m['valid_first'],n)}</td><td>{fmt(m['faithful_first'],n)}</td><td>{fmt(m['final_ok'],n)}</td><td>{fmt(m['pattern_first'],n)}</td><td>{ov}</td><td>{m['loops']}</td><td>{m['mean_seconds']}</td><td>{m['mean_attempts']}</td></tr>"
    tech += f"</table><p class='mut'>Peak memory {sc['ALL']['peak_mem_gb']} GB. First-attempt failures: {E(', '.join(f['id'] for f in fails) or 'none')}</p>"
    if fails:
        tech += "<details><summary>Failed first attempts</summary><table><tr><th>id</th><th>issues</th><th>fixed on retry</th></tr>" + "".join(f"<tr><td>{E(f['id'])}</td><td>{E('; '.join(f['first_issues']))}</td><td>{f['final_ok']}</td></tr>" for f in fails) + "</table></details>"
tech += "<h2>Briefs</h2><details><summary>All 60 held-out briefs</summary>" + "".join(f"<div class='card'><b>{E(b['id'])}</b> {E(b['brand'])} <span class='pill'>{E(b['pattern'])}</span><br>{E(b['goal'])}<ul>" + "".join(f"<li>{E(f)}</li>" for f in b["facts"]) + "</ul></div>" for b in bench.values()) + "</details></main></body></html>"
(out / "technical" / "index.html").write_text(tech)
print("blind:", out / "blind/index.html", "technical:", out / "technical/index.html", "| briefs", len(items), "| key entries", len(key))
