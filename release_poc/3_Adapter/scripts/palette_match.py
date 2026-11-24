"""Automated palette match: how many of the chromatic and dark colors named in a brief's visual direction
appear in the theme of a generated specification.

Rule (applied identically to every system):
  * Each named color maps to a reference swatch (REF below). Light neutrals (white, ivory, cream, parchment,
    warm white, pale grey) are not scored, because the theme's default surface already supplies them.
  * A named color is matched when the theme's primary or accent color lies within TOL of its swatch in CIELAB
    (Delta E 1976). Dark neutrals (black, near black, jet black, charcoal) are also matched when theme.page is "dark".
  * Score for a specification = matched named colors / scored named colors. Score for a run = mean over briefs.
Usage: python palette_match.py SPEC_DIR_OR_JSON [TOL]   (briefs: final24b; ids h01 to h24)
"""
import json, sys, pathlib, math

REF = {
 "charcoal": "#36454f", "steel blue": "#4682b4", "soft teal": "#5fb3b3", "sand": "#c2b280",
 "deep plum": "#5e2a5e", "plum": "#673147", "warm yellow": "#f4c430", "slate grey": "#708090",
 "copper": "#b87333", "magenta": "#ff00ff", "electric violet": "#8f00ff", "near black": "#111111",
 "burgundy": "#800020", "cobalt blue": "#0047ab", "coral": "#ff7f50", "bright orange": "#ff7a00",
 "deep green": "#0b5d3b", "tomato red": "#ff6347", "olive green": "#6b8e23", "midnight blue": "#191970",
 "hot red": "#e60026", "bright yellow": "#ffe100", "moss green": "#8a9a5b", "soft peach": "#ffcba4",
 "deep indigo": "#2e1a6e", "electric amber": "#ffbf00", "warm grey": "#8c8279", "teal": "#008080",
 "warm gold": "#d4a017", "hot pink": "#ff1493", "sky blue": "#87ceeb", "navy": "#001f5b", "lime": "#a3e635",
 "muted gold": "#b8a04a", "sunset orange": "#fd5e53", "bright magenta": "#ff00aa", "warm amber": "#ffb000",
 "deep blue": "#0a2a6b", "peach": "#ffcba4", "lilac": "#c8a2c8", "terracotta": "#e2725b", "sage": "#9caf88",
 "electric lime": "#ccff00", "jet black": "#0a0a0a", "black": "#0a0a0a",
}
DARK_NEUTRAL = {"charcoal", "near black", "jet black", "black"}
# named colors per brief, read from the visual direction text (light neutrals omitted)
NAMED = {
 "h01": ["charcoal", "steel blue"], "h02": ["soft teal", "sand"], "h03": ["deep plum", "warm yellow"],
 "h04": ["slate grey", "copper"], "h05": ["magenta", "electric violet", "near black"], "h06": ["burgundy"],
 "h07": ["cobalt blue", "coral"], "h08": ["bright orange", "deep green"], "h09": ["tomato red", "olive green"],
 "h10": ["midnight blue"], "h11": ["hot red", "charcoal", "bright yellow"], "h12": ["moss green", "soft peach"],
 "h13": ["deep indigo", "electric amber"], "h14": ["deep green", "warm grey"], "h15": ["teal", "warm gold"],
 "h16": ["copper", "hot pink", "black"], "h17": ["sky blue", "navy", "lime"], "h18": ["navy", "muted gold"],
 "h19": ["sunset orange", "bright magenta", "deep plum"], "h20": ["warm amber", "deep blue"],
 "h21": ["hot pink", "peach", "lilac"], "h22": ["steel blue"], "h23": ["terracotta", "sage"],
 "h24": ["electric lime", "jet black"],
}
def lab(h):
    h = h.lstrip("#"); r, g, b = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: ((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92
    r, g, b = f(r), f(g), f(b)
    x = (.4124*r + .3576*g + .1805*b) / .95047; y = .2126*r + .7152*g + .0722*b; z = (.0193*r + .1192*g + .9505*b) / 1.08883
    g2 = lambda t: t ** (1/3) if t > .008856 else 7.787*t + 16/116
    return 116*g2(y) - 16, 500*(g2(x) - g2(y)), 200*(g2(y) - g2(z))
def de(a, b):
    return math.dist(lab(a), lab(b))
def score(spec, ids_named, tol):
    th = spec.get("theme", {}); cols = [c for c in (th.get("primary"), th.get("accent")) if isinstance(c, str) and c.startswith("#") and len(c) == 7]
    hit = 0
    for n in ids_named:
        ok = any(de(c, REF[n]) <= tol for c in cols)
        if not ok and n in DARK_NEUTRAL and th.get("page") == "dark": ok = True
        hit += ok
    return hit / len(ids_named)
def run(spec_dir, tol):
    p = pathlib.Path(spec_dir); out = {}
    if p.is_file():
        d = json.load(open(p)); items = d.items()
        items = [(k, v.get("spec", v)) for k, v in items]
    else:
        items = [(f.stem, json.load(open(f))) for f in sorted(p.glob("*.json"))]
    for k, s in items:
        if k in NAMED: out[k] = score(s, NAMED[k], tol)
    return out
if __name__ == "__main__":
    tol = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    r = run(sys.argv[1], tol); print(len(r), "briefs, mean palette match", round(sum(r.values())/len(r), 3))
