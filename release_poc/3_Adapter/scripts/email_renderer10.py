"""Renderer 10 = renderer 9 + art7 + new hero compositions.
  stage : full-bleed layered art with the live headline set over it (bulletproof background image with VML fallback for Outlook)
  type  : typographic poster, no artwork. Oversized headline, accent rule, color-blocked panel
  stat2 : monumental numeral (from the spec's headline) over layered art
All text stays live. Images are decoration. Existing variants are untouched."""
import copy
import art6, art7
import email_renderer6 as R6
import email_renderer9 as R9
import email_renderer5 as R5
from email_renderer5 import E, SANS, on, ratio, wrap, Pg, btn_block
from email_renderer6 import H, eyebrow, _STATE, sec_bg, _row

import numpy as np
from PIL import Image


def _scrim(im):
    """Darken the art so live text on it always reads: a base dim, a stronger dim on the text side, and a bottom fade. Returns (image, False)."""
    a = np.asarray(im.convert("RGB")).astype(np.float32); H, W = a.shape[:2]
    x = np.linspace(0, 1, W)[None, :]; y = np.linspace(0, 1, H)[:, None]
    dim = 0.30 + 0.30 * (1 - x) ** 1.3 + 0.20 * y
    f = 1 - np.clip(dim, 0, 0.85)
    out = a * f[..., None]
    for _ in range(4):
        lum = (0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2])[:, : int(W * 0.8)].mean()
        if lum <= 105: break
        out *= 0.82
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), False


NEW_VARIANTS = ["stage", "type", "stat2"]
_prev_hero = R6.NEW["hero"]


def _bgimg(c, w, h, img_tag_src, bgc, inner, pad):
    """Bulletproof background: HTML background attr + css, VML for Outlook."""
    vml = (f'<!--[if gte mso 9]><v:rect xmlns:v="urn:schemas-microsoft-com:vml" fill="true" stroke="false" style="width:{w}px;height:{h}px;">'
           f'<v:fill type="frame" src="{E(img_tag_src)}" color="{bgc}" /><v:textbox inset="0,0,0,0"><![endif]-->')
    return (f'<tr><td class="px" background="{E(img_tag_src)}" bgcolor="{bgc}" valign="middle" style="background:{bgc} url({E(img_tag_src)}) center/cover no-repeat;padding:0;">'
            f'{vml}<div style="padding:{pad};">{inner}</div><!--[if gte mso 9]></v:textbox></v:rect><![endif]--></td></tr>')


def _display(c, text, size, color, align, em=None, mb=14):
    em_html = E(text)
    if em and em in text:
        a, b = text.split(em, 1)
        col = c.accent if ratio(c.accent, _STATE.get("bgc", "#000000")) >= 3 else color
        em_html = f'{E(a)}<span style="color:{col};font-style:italic;">{E(em)}</span>{E(b)}'
    return (f'<div class="h1" style="font-family:{c.hfont};font-size:{size}px;line-height:1.04;letter-spacing:-1.5px;font-weight:bold;color:{color};'
            f'text-align:{align};padding:0 0 {mb}px 0;">{em_html}</div>')


def _rule(c, align, color=None):
    col = color or c.accent
    m = {"left": "0 auto 0 0", "center": "0 auto", "right": "0 0 0 auto"}[align]
    return f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="{align}" style="margin:{m};"><tr><td width="56" height="5" bgcolor="{col}" style="background:{col};font-size:1px;line-height:5px;">&nbsp;</td></tr></table><div style="font-size:1px;line-height:16px;">&nbsp;</div>'


def s_hero10(c, s):
    v = s.get("variant")
    if v not in NEW_VARIANTS:
        return _prev_hero(c, s)
    bg = sec_bg(s) if s.get("bg") else "primary"
    bgc, ink, muted, lab, _ = c.colors(bg)
    em = s.get("headline_em")
    _STATE["em"], _STATE["chip"], _STATE["bgc"] = em, bool(s.get("chip")), bgc
    try:
        al = "left" if (s.get("image") or {}).get("side", "left") != "center" else "center"
        btn = btn_block(c, bg, al, True) if s.get("button") else ""
        badge = c.tag(art6.badge(s["badge"], 180, c.pal), 84, 84, s["badge"], "margin:0 0 14px 0;") if s.get("badge") else ""
        head_len = len(str(s["headline"]))
        size = 52 if head_len <= 28 else (46 if head_len <= 40 else 40)
        if s.get("scale") == "display": size += 8
        if v == "type":
            inner = (badge + eyebrow(c, s.get("eyebrow"), lab, al) + _rule(c, al) + _display(c, s["headline"], size + 4, ink, al, em, 16) + Pg(c, s.get("sub"), ink, 18, al, 20) + btn)
            return _row(inner, bgc, f"{int(c.V * 1.5)}px {c.P}px {int(c.V * 1.3)}px {c.P}px")
        im = s.get("image") or {"art": "mesh", "shape": "plain"}
        kind = im.get("art") if im.get("art") in art6.ART_KINDS else "mesh"
        full = c.photo({"art": kind, "shape": "plain"}, 600, 380, "plain", 9)
        full, light = _scrim(full)
        src = c.put(full)
        if v == "stat2":
            inner = (eyebrow(c, s.get("eyebrow"), "#ffffff", al) +
                     f'<div style="font-family:{c.hfont};font-size:110px;line-height:1;font-weight:bold;letter-spacing:-4px;color:{c.accent if ratio(c.accent, "#0b1220") >= 3 else "#ffffff"};text-align:{al};padding:0 0 6px 0;">{E((s.get("stat") or {}).get("value") or s["headline"].split()[0])}</div>'
                     + (f'<div style="font-family:{SANS};font-size:13px;letter-spacing:1px;text-transform:uppercase;color:#ffffff;padding:0 0 10px 0;text-align:{al};">{E(s["stat"].get("label"))}</div>' if isinstance(s.get("stat"), dict) and s["stat"].get("label") else "") + _display(c, s["headline"], 28, "#ffffff", al, em, 10) + Pg(c, s.get("sub"), "#ffffff", 17, al, 18) + btn)
        else:
            inner = (badge + eyebrow(c, s.get("eyebrow"), "#ffffff", al) + _display(c, s["headline"], size, "#ffffff", al, em, 14) + Pg(c, s.get("sub"), "#ffffff", 18, al, 20) + btn)
        return _bgimg(c, 600, 380, src, bgc, inner, f"{int(c.V * 1.6)}px {c.P}px {int(c.V * 1.5)}px {c.P}px")
    finally:
        _STATE["em"], _STATE["chip"] = None, False


R6.NEW["hero"] = s_hero10
R5.RENDER["hero"] = R6._with_edge(s_hero10)
render10 = R6.render6


# ---- variety: when the same procedural art kind is requested again within one email, vary it inside a family so tiles never repeat
FAMILY = {"gradient": ["gradient", "mesh", "aurora", "ribbons"], "waves": ["waves", "ribbons", "aurora", "contour"], "dots": ["dots", "riso", "bauhaus"],
          "rings": ["rings", "orbit", "contour"], "sunburst": ["sunburst", "riso", "bauhaus"], "skyline": ["skyline", "glass", "aurora"],
          "mosaic": ["mosaic", "bauhaus", "riso"], "petals": ["petals", "riso", "mesh"], "network": ["network", "orbit", "contour"], "stripes": ["stripes", "ribbons", "bauhaus"]}
_orig_photo = R6.Ctx6.photo


def _photo10(self, im, w, h, shape=None, seed=1):
    art = im.get("art")
    cnt = getattr(self, "_artcount", None)
    if cnt is None:
        cnt = self._artcount = {}
    if art in FAMILY and not (self.by_id.get(art) and self.by_id[art].get("file")):
        n = cnt.get(art, 0); cnt[art] = n + 1
        im = dict(im); im["art"] = FAMILY[art][n % len(FAMILY[art])]
    return _orig_photo(self, im, w, h, shape, seed)


R6.Ctx6.photo = _photo10
