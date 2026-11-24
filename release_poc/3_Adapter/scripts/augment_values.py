"""Value-substitution augmentation: re-instantiates each training example with different dates, prices, times, percentages, phone numbers and counts,
changed consistently in the brief and in the target spec. Every new pair must pass the schema and fact validators and render, or it is dropped.
Purpose: teach the model to copy values from the brief exactly instead of recalling values seen in training."""
import json, re, random, copy, datetime, pathlib, sys, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import email_spec10 as S
import prompting10
try:
    from email_renderer11 import render11
except Exception:
    render11 = None

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
WD = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MRE = "(?:" + "|".join(MONTHS) + ")"
DATE_FULL = rf"(?:(?P<wd>{'|'.join(WD)}), )?(?P<m>{MRE}) (?P<d>\d{{1,2}}), (?P<y>20\d\d)"
DATE_PART = rf"(?P<m2>{MRE}) (?P<d2>\d{{1,2}})(?![\d,]|\w)"
TIME = r"(?P<h>\d{1,2}):(?P<mi>\d\d) (?P<ap>[AP]M)"
PHONE = r"(?P<ph>555-\d{4})"
MONEY = r"(?P<money>\$\d[\d,]*(?:\.\d+)?)"
PCT = r"(?P<pct>\d+(?:\.\d+)?%)"
BIGN = r"(?<![\w#.$/:-])(?P<big>\d{1,3}(?:,\d{3})+)(?![\w,])"
INT = r"(?<![\w#.$/:,-])(?P<int>\d{1,4})(?![\w.,%/:-])"
RX = re.compile("|".join([DATE_FULL, DATE_PART, TIME, PHONE, MONEY, PCT, BIGN, INT]))


def make_mapper(rng):
    mp = {}; dates = {}

    def newdate(key):
        if key not in dates:
            base = datetime.date(2027, 1, 1) + datetime.timedelta(days=rng.randrange(0, 330))
            dates[key] = base
        return dates[key]

    def fmtmoney(old):
        v = float(old[1:].replace(",", ""))
        if v <= 0: return old
        f = rng.choice([0.6, 0.75, 0.8, 1.25, 1.5, 1.8, 2.0, 2.5])
        nv = v * f
        nv = round(nv / (5 if v >= 20 else 1)) * (5 if v >= 20 else 1) if v >= 5 else round(nv, 2)
        if nv == v: nv = v + (5 if v >= 20 else 1)
        s = f"{nv:,.2f}" if "." in old else f"{int(nv):,}"
        return "$" + s

    def sub(m):
        t = m.group(0)
        if t in mp: return mp[t]
        if m.group("m") and m.group("y"):
            key = (m.group("m"), m.group("d"), m.group("y"))
            nd = newdate(key)
            wd = (WD[nd.weekday()] + ", ") if m.group("wd") else ""
            out = f"{wd}{MONTHS[nd.month - 1]} {nd.day}, {nd.year}"
            mp[t] = out
            mp[f"{m.group('m')} {m.group('d')}"] = f"{MONTHS[nd.month - 1]} {nd.day}"
            return out
        if m.group("m2"):
            key = None
            for k, v in dates.items():
                if k[0] == m.group("m2") and k[1] == m.group("d2"): key = k
            if key is None:
                key = (m.group("m2"), m.group("d2"), "p")
                nd = newdate(key)
            else:
                nd = dates[key]
            out = f"{MONTHS[nd.month - 1]} {nd.day}"; mp[t] = out; return out
        if m.group("h"):
            h = int(m.group("h")); nh = ((h - 1 + rng.choice([-3, -2, -1, 1, 2, 3])) % 12) + 1
            out = f"{nh}:{m.group('mi')} {m.group('ap')}"; mp[t] = out; return out
        if m.group("ph"):
            out = "555-%04d" % rng.randrange(100, 9999); mp[t] = out; return out
        if m.group("money"):
            out = fmtmoney(t); mp[t] = out; return out
        if m.group("pct"):
            v = float(t[:-1]); nv = max(1, round(v * rng.choice([0.5, 0.75, 1.5, 2])));
            out = (f"{nv}%" if "." not in t else f"{v * 1.5:.1f}%")
            if out == t: out = f"{int(v) + 5}%"
            mp[t] = out; return out
        if m.group("big"):
            v = int(t.replace(",", "")); nv = int(round(v * rng.choice([0.6, 0.8, 1.3, 1.6, 2.2]), -2)) or v + 100
            out = f"{nv:,}"; mp[t] = out; return out
        if m.group("int"):
            v = int(t)
            if 1900 <= v <= 2100: return t
            if v <= 1: return t
            nv = max(2, v + rng.choice([-3, -2, -1, 1, 2, 3, 5, 10]) if v > 6 else v + rng.choice([1, 2, 3, 4]))
            if nv == v: nv = v + 1
            mp[t] = str(nv); return str(nv)
        return t
    return sub


SKIP_KEYS = {"id", "split", "pattern", "type", "variant", "art", "shape", "side", "edge", "kind", "tone", "bg", "em_style", "scale", "url", "unsubscribe_url", "tags", "primary", "accent", "page", "surface", "font", "density", "corners", "button", "align", "link", "alt"}


def walk(o, f, key=None):
    if isinstance(o, dict): return {k: walk(v, f, k) for k, v in o.items()}
    if isinstance(o, list): return [walk(x, f, key) for x in o]
    if isinstance(o, str):
        if key in SKIP_KEYS or o.startswith("#") or o.startswith("http"): return o
        return f(o)
    return o


def augment(ex, rng):
    sub = make_mapper(rng)
    # discover entities from the brief first so spec uses the same mapping
    b0 = ex["brief"]; txt = " ".join(b0["facts"]) + " " + " ".join(b0["must_include"]) + " " + b0["goal"]
    RX.sub(sub, txt)
    f = lambda s: RX.sub(sub, s)
    b = walk(b0, f); sp = walk(ex["spec"], f)
    return b, sp


def check(b, sp):
    sp2, _ = S.normalize(copy.deepcopy(sp), b)
    if S.check_schema(sp2, b): return False
    if S.check_facts(sp2, b): return False
    if render11 is not None:
        try: render11(sp2, b, asset_dir=None, asset_base="assets/", inline=True)
        except Exception: return False
    return True


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parent.parent
    ex = json.load(open(root / "data/ft_v19/examples.json"))
    base_rows = [json.loads(l) for l in open(root / "data/ft_v20/train.jsonl")]
    valid_rows = [json.loads(l) for l in open(root / "data/ft_v20/valid.jsonl")]
    rng = random.Random(21); out = []; stats = collections.Counter()
    for e in ex:
        if e["split"] != "train": continue
        got = 0
        for tries in range(8):
            if got >= 2: break
            b, sp = augment(e, rng)
            if json.dumps(b) == json.dumps(e["brief"]): stats["nochange"] += 1; continue
            if not check(b, sp): stats["fail"] += 1; continue
            b["id"] = f"{e['id']}v{got + 1}"
            out.append({"id": b["id"], "condition": "B", "messages": [{"role": "user", "content": prompting10.build_prompt(b, "B")}, {"role": "assistant", "content": json.dumps(sp)}]})
            got += 1; stats["ok"] += 1
    d = root / "data/ft_v21"; d.mkdir(exist_ok=True)
    train = [r for r in base_rows if r["condition"] == "B"] + out
    rng.shuffle(train)
    with open(d / "train.jsonl", "w") as o:
        for r in train: o.write(json.dumps(r) + "\n")
    with open(d / "valid.jsonl", "w") as o:
        for r in valid_rows:
            if r["condition"] == "B": o.write(json.dumps(r) + "\n")
    print(dict(stats), "train rows", len(train), "augmented", len(out))
