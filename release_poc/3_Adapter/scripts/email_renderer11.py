"""Renderer 11 = renderer 10 + art8 kinds + hero variant "mark" (monumental uppercase wordmark headline over bold art)."""
import art6, art7, art8
import email_renderer10 as R10
import email_renderer6 as R6
import email_renderer5 as R5
from email_renderer5 import E, Pg, btn_block
from email_renderer6 import eyebrow, _STATE, sec_bg
from email_renderer10 import _scrim, _bgimg, _display, _rule
import numpy as np
from PIL import Image


def _scrim2(im):
    """Colour-preserving scrim: dim toward the art's own deep tone instead of grey, strongest on the text side and bottom."""
    a = np.asarray(im.convert("RGB")).astype(np.float32); H, W = a.shape[:2]
    flat = a.reshape(-1, 3); lum = flat @ np.array([0.299, 0.587, 0.114])
    tint = flat[lum <= np.percentile(lum, 8)].mean(axis=0) * 0.55
    x = np.linspace(0, 1, W)[None, :]; y = np.linspace(0, 1, H)[:, None]
    m = np.clip(0.22 + 0.5 * (1 - x) ** 1.2 + 0.18 * y, 0, 0.88)[..., None]
    out = a * (1 - m) + tint * m
    for _ in range(5):
        l = (0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2])[:, : int(W * 0.75)].mean()
        if l <= 100: break
        out = out * 0.88 + tint * 0.12
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), False


R10._scrim = _scrim2
_scrim = _scrim2

_prev = R6.NEW["hero"]
LIGHT_ART = {"collage"}


def s_hero11(c, s):
    if s.get("variant") != "mark":
        return _prev(c, s)
    bg = sec_bg(s) if s.get("bg") else "primary"
    bgc, ink, muted, lab, _ = c.colors(bg)
    _STATE["em"], _STATE["chip"], _STATE["bgc"] = None, bool(s.get("chip")), bgc
    try:
        im = s.get("image") or {"art": "shapes"}
        kind = im.get("art") if im.get("art") in art6.ART_KINDS else "shapes"
        al = "left"
        btn = btn_block(c, bg, al, True) if s.get("button") else ""
        full = c.photo({"art": kind, "shape": "plain"}, 600, 400, "plain", 11)
        light = kind in LIGHT_ART
        if not light:
            full, _ = _scrim(full)
        src = c.put(full)
        col = "#0b1220" if light else "#ffffff"
        head = str(s["headline"]).upper()
        n = len(head)
        size = 76 if n <= 14 else (64 if n <= 22 else (52 if n <= 34 else 42))
        inner = (eyebrow(c, s.get("eyebrow"), col, al) +
                 f'<div class="h1" style="font-family:{c.hfont};font-size:{size}px;line-height:0.98;letter-spacing:-2.5px;font-weight:bold;color:{col};text-align:{al};padding:0 0 16px 0;">{E(head)}</div>'
                 + Pg(c, s.get("sub"), col, 18, al, 20) + btn)
        return _bgimg(c, 600, 400, src, bgc, inner, f"{int(c.V * 1.8)}px {c.P}px {int(c.V * 1.6)}px {c.P}px")
    finally:
        _STATE["em"], _STATE["chip"] = None, False


R6.NEW["hero"] = s_hero11
R5.RENDER["hero"] = R6._with_edge(s_hero11)
render11 = R6.render6
