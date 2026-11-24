"""Renderer 9: renderer7 plus capability fixes so the model's creative decisions actually appear.
1. A hero that asks for an image on a variant that cannot draw one is upgraded (poster/band/banner/text -> scene, minimal -> split).
2. The 'gradient' art no longer blends the primary and accent colors into mud: it is a deep-to-primary field with bold accent shapes.
3. Badge text is fitted to the sticker instead of clipping."""
import copy, math
from PIL import Image, ImageDraw
import art6
import email_renderer7 as R7
from email_renderer7 import *  # noqa
import email_renderer6 as R6

_old_surface = art6.art_surface
def _mix(a, b, t): return art6._mix(b, a, t)
def art_surface9(kind, w, h, pal, seed=1):
    if kind != "gradient": return _old_surface(kind, w, h, pal, seed)
    W, H = w * 2, h * 2
    im = Image.new("RGB", (W, H), pal.primary); d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=_mix(pal.deep, pal.primary, 0.25 + 0.75 * (1 - y / max(1, H - 1)) ** 1.2))
    d.ellipse([W * 0.52, -H * 0.55, W * 1.35, H * 0.7], fill=_mix(pal.accent, pal.primary, 0.12))
    d.ellipse([-W * 0.25, H * 0.35, W * 0.55, H * 1.35], fill=_mix(pal.primary, pal.deep, 0.55))
    d.ellipse([W * 0.62, H * 0.42, W * 0.95, H * 0.42 + W * 0.33], fill=_mix(pal.accent, "#ffffff", 0.25))
    return im.resize((w, h), Image.LANCZOS)
art6.art_surface = art_surface9

_old_badge = art6.badge
def badge9(text, size, pal):
    S = size * art6.SS
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    n = 18; pts = []
    for i in range(n * 2):
        a = i / (n * 2) * 2 * math.pi; rr = S / 2 * (1.0 if i % 2 == 0 else 0.88)
        pts.append((S / 2 + math.cos(a) * rr, S / 2 + math.sin(a) * rr))
    fill = pal.accent; d.polygon(pts, fill=fill)
    words = text.split()
    for fs in [0.16, 0.145, 0.13, 0.115, 0.1, 0.09, 0.08]:
        f = art6.font(int(S * fs)); lines, cur = [], ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if d.textlength(t, font=f) < S * 0.70: cur = t
            else:
                if cur: lines.append(cur)
                cur = wd
        lines.append(cur)
        if len(lines) <= 3 and all(d.textlength(l, font=f) < S * 0.74 for l in lines): break
    rgb = art6._rgb(fill); lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    col = "#ffffff" if lum < 150 else "#111827"; lh = int(S * (fs + 0.02)); y = S / 2 - lh * len(lines) / 2
    for ln in lines:
        d.text(((S - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=col); y += lh
    return im.resize((size, size), Image.LANCZOS) if hasattr(art6, "SS") else im
try:
    _probe = _old_badge("x", 20, None)
except Exception:
    _probe = None
# only replace when the original returns an image of the requested size (keeps the same contract)
import inspect
_src = inspect.getsource(_old_badge)
if "resize" in _src:
    art6.badge = badge9
UP = {"poster": "scene", "band": "scene", "banner": "scene", "text": "scene", "minimal": "split"}
_prev = R6.NEW["hero"]
def s_hero9(c, s):
    if s.get("image") and s.get("variant") in UP:
        s = copy.deepcopy(s); s["variant"] = UP[s["variant"]]
        s["image"].setdefault("shape", "plain")
        if s["variant"] == "scene" and s["image"].get("shape") in (None, ""): s["image"]["shape"] = "plain"
        if s["variant"] == "split" and s["image"].get("shape") in (None, "", "plain"): s["image"]["shape"] = "rounded"
    return _prev(c, s)
R6.NEW["hero"] = s_hero9
try:
    import email_renderer5 as R5; R5.RENDER["hero"] = s_hero9
except Exception: pass
render9 = R6.render6
