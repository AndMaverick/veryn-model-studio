"""Renderer 6: executes the creative instructions the model writes in a spec6 (image slots with shapes, section edges, badges, portraits, logos, tiles,
split/framed/scene heroes, emphasised headline words, tag-style eyebrows). Built on renderer 5. The renderer decides nothing creative: every shape, art style,
edge, side and arrangement comes from the spec. Defaults apply only where a field is missing.
render6(spec, brief, asset_dir=None, asset_base="assets/", inline=False) -> (html, notes, assets{filename: png bytes})
Images are PNG files with the shapes baked in (Outlook ignores CSS shapes). They must be hosted at asset_base for real sends; inline=True embeds them as
data URIs for browser previews only (Outlook does not display data URIs)."""
import base64, os
import email_renderer5 as R
import art6
from email_renderer5 import E, SANS, mix, on, ratio, darken, lighten, wrap, H as _H0, Pg, eyebrow as _EYE0, btn_block

_STATE = {"c": None, "em": None, "chip": False}
HERO_DEFAULT_BG = {"band": "primary", "banner": "tint", "poster": "primary", "split": "primary", "framed": "none", "scene": "primary"}
SEC_DEFAULT_BG = {"quote": "tint", "event": "tint", "offer": "accent"}


def sec_bg(s):
    if s.get("bg"):
        return s["bg"]
    t = s["type"]
    if t == "hero":
        return HERO_DEFAULT_BG.get(s.get("variant"), "none")
    if t == "cta":
        return "primary" if s.get("variant") == "banner" else "none"
    return SEC_DEFAULT_BG.get(t, "none")


class Ctx6(R.Ctx):
    def __init__(self, spec, brief):
        super().__init__(spec, brief)
        self.pal = art6.Pal(self.primary, self.accent)
        self.assets, self.n = {}, 0
        self.asset_dir, self.asset_base, self.inline = _STATE.get("dir"), _STATE.get("base", "assets/"), _STATE.get("inline", False)
        self.by_id = {a["id"]: a for a in (brief.get("assets") or []) if isinstance(a, dict) and a.get("id")}
        secs = spec["sections"]
        self.nextbg = {}
        for i, s in enumerate(secs):
            self.nextbg[id(s)] = sec_bg(secs[i + 1]) if i + 1 < len(secs) else None
        self.dark_page = spec["theme"]["page"] == "dark"
        _STATE["c"] = self

    def put(self, img):
        data = art6.png(img)
        name = art6.name_for(data)
        self.assets[name] = data
        if self.inline:
            return "data:image/png;base64," + base64.b64encode(data).decode()
        return (self.asset_base + name) if self.asset_base.endswith(":") else (self.asset_base.rstrip("/") + "/" + name)

    def tag(self, img, w, h, alt="", style="", scale=True):
        src = self.put(img)
        return (f'<img src="{E(src)}" width="{w}" height="{h}" alt="{E(alt)}" style="display:block;width:{w}px;max-width:100%;height:auto;border:0;outline:none;'
                f'text-decoration:none;{style}">')

    def photo(self, im, w, h, shape=None, seed=1):
        art = im.get("art")
        a = self.by_id.get(art)
        f = None
        if a and a.get("file"):
            f = a["file"] if os.path.isabs(a["file"]) or not self.asset_dir else os.path.join(self.asset_dir, a["file"])
        kind = art if art in art6.ART_KINDS else ([k for k in art6.ART_KINDS if k != "gradient"][sum(map(ord, str(art))) % (len(art6.ART_KINDS) - 1)] if not f else "gradient")
        return art6.compose(kind, shape or im.get("shape") or "rounded", w * 2, h * 2, self.pal, seed, f)


# ------------------------------------------------------------------ text helpers that honour headline_em and chip
def H(c, text, size, color, align="left", mb=10, weight="bold", cls="h"):
    em = _STATE.get("em")
    if em and cls == "h1" and em in text:
        a, b = text.split(em, 1)
        col = c.accent if ratio(c.accent, _STATE.get("bgc", "#ffffff")) >= 3 else color
        inner = f'{E(a)}<span style="font-style:italic;color:{col};">{E(em)}</span>{E(b)}'
        return (f'<div class="{cls}" style="font-family:{c.hfont};font-size:{size}px;line-height:1.2;font-weight:{weight};color:{color};text-align:{align};'
                f'padding:0 0 {mb}px 0;">{inner}</div>')
    return _H0(c, text, size, color, align, mb, weight, cls)


def eyebrow(c, text, color, align="left"):
    if text and _STATE.get("chip"):
        bgc = _STATE.get("bgc", "#ffffff")
        fill = c.accent
        return (f'<div style="padding:0 0 12px 0;text-align:{align};"><span style="display:inline-block;background:{fill};color:{on(fill)};font-family:{SANS};font-size:11px;font-weight:bold;'
                f'letter-spacing:1px;text-transform:uppercase;padding:5px 12px;border-radius:999px;">{E(text)}</span></div>')
    return _EYE0(c, text, color, align)


R.H = H
R.eyebrow = eyebrow


def _row(inner, bgc, pad="0"):
    return f'<tr><td class="px" bgcolor="{bgc}" style="background:{bgc};padding:{pad};">{inner}</td></tr>'


def two_col(left, right, wl, wr, valign_l="middle", valign_r="middle", pad_l="0 0 12px 0", pad_r="0 0 12px 0"):
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
            f'<td class="stack" width="{wl}%" valign="{valign_l}" style="padding:{pad_l};">{left}</td><td class="gap" width="{100 - wl - wr}%">&nbsp;</td>'
            f'<td class="stack" width="{wr}%" valign="{valign_r}" style="padding:{pad_r};">{right}</td></tr></table>')


# ------------------------------------------------------------------ sections
_s_hero5 = R.s_hero


def s_hero(c, s):
    v = s["variant"]
    bg = sec_bg(s)
    bgc, ink, muted, lab, _ = c.colors(bg)
    _STATE["em"], _STATE["chip"], _STATE["bgc"] = s.get("headline_em"), bool(s.get("chip")), bgc
    try:
        if v not in ("split", "framed", "scene"):
            return _s_hero5(c, s) if not s.get("badge") and not s.get("image") else _hero_with_extras(c, s, bg)
        im = s.get("image") or {"art": "gradient", "shape": "rounded"}
        al = "left"
        if v == "split":
            head = eyebrow(c, s.get("eyebrow"), lab) + H(c, s["headline"], 34, ink, "left", 12, cls="h1") + Pg(c, s.get("sub"), ink, 17, "left", 14)
            btn = btn_block(c, bg, "left", True) if s.get("button") else ""
            shape = im.get("shape") or "arch"
            pic = c.tag(c.photo(im, 232, 264, shape, 3), 232, 264, im.get("alt", ""), "margin:0 auto;")
            badge = ""
            if s.get("badge"):
                badge = (f'<div style="padding:0 0 6px 0;text-align:right;">' + c.tag(art6.badge(s["badge"], 180, c.pal), 90, 90, s["badge"], "margin:0 0 -14px auto;") + '</div>')
            right = badge + pic
            side = im.get("side", "right")
            body = (two_col(right, head + btn, 40, 56, "bottom", "middle", "0", "0 0 28px 0") if side == "left"
                    else two_col(head + btn, right, 56, 40, "middle", "bottom", "0 0 28px 0", "0"))
            return _row(body, bgc, f"{c.V}px {c.P}px 0 {c.P}px")
        if v == "framed":
            card = c.primary
            cb, cink, cmuted, clab, _ = c.colors("primary")
            _STATE["bgc"] = cb
            inner = (eyebrow(c, s.get("eyebrow"), clab, "center") + H(c, s["headline"], 34, cink, "center", 12, cls="h1") + Pg(c, s.get("sub"), cink, 17, "center", 16))
            pic = c.tag(c.photo(im, 480, 210, im.get("shape") or "dither", 4), 480, 210, im.get("alt", ""), "margin:0 auto;")
            btn = btn_block(c, "primary", "center", True) if s.get("button") else ""
            box = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td align="center" bgcolor="{card}" '
                   f'style="background:{card};border-radius:{max(c.rad, 18)}px;padding:30px 20px 24px 20px;">{inner}{pic}<div style="font-size:1px;line-height:18px;">&nbsp;</div>{btn}</td></tr></table>')
            return _row(box, bgc, f"{int(c.V * 0.6)}px {int(c.P * 0.6)}px")
        # scene
        full = (im.get("shape") or "plain") == "plain"
        w, h = (600, 250) if full else (520, 230)
        pic = c.tag(c.photo(im, w, h, im.get("shape") or "plain", 5), w, h, im.get("alt", ""), "margin:0 auto;")
        top = _row(pic, bgc, "0" if full else f"{int(c.V * 0.6)}px 0 0 0") if full else f'<tr><td align="center" bgcolor="{bgc}" style="background:{bgc};padding:{int(c.V * 0.6)}px 0 0 0;">{pic}</td></tr>'
        if full:
            top = f'<tr><td bgcolor="{bgc}" style="background:{bgc};padding:0;line-height:0;font-size:0;">{pic}</td></tr>'
        head = eyebrow(c, s.get("eyebrow"), lab, "center") + H(c, s["headline"], 36, ink, "center", 12, cls="h1") + Pg(c, s.get("sub"), ink, 17, "center", 14)
        btn = btn_block(c, bg, "center", True) if s.get("button") else ""
        if s.get("badge"):
            head = c.tag(art6.badge(s["badge"], 180, c.pal), 90, 90, s["badge"], "margin:0 auto 10px auto;") + head
        return top + wrap(c, head + btn, bg, int(c.V * 1.1))
    finally:
        _STATE["em"], _STATE["chip"] = None, False


def _hero_with_extras(c, s, bg):
    """Existing variants plus a badge and/or image: render the classic hero, then add the badge above its headline."""
    base = _s_hero5(c, s)
    if s.get("badge"):
        bgc = c.colors(bg)[0]
        b = c.tag(art6.badge(s["badge"], 180, c.pal), 84, 84, s["badge"], "margin:0 auto;")
        base = f'<tr><td class="px" bgcolor="{bgc}" align="center" style="background:{bgc};padding:{c.V}px {c.P}px 0 {c.P}px;">{b}</td></tr>' + base
    return base


_s_text5 = R.s_text


def s_text(c, s):
    im = s.get("image")
    if not im:
        return _s_text5(c, s)
    bg = sec_bg(s)
    bgc, ink, muted, lab, _ = c.colors(bg)
    shape = im.get("shape") or "rounded"
    size = 200
    pic = c.tag(c.photo(im, size, size, shape, 6), size, size, im.get("alt", ""), "margin:0 auto;")
    copy = (H(c, s["heading"], 22, ink, "left", 8, cls="h2") if s.get("heading") else "") + Pg(c, s["body"], ink, None, "left", 0)
    side = im.get("side", "right")
    body = two_col(pic, copy, 36, 60) if side == "left" else two_col(copy, pic, 60, 36)
    return wrap(c, body, bg)


_s_alt5 = R.s_alternating


def s_alternating(c, s):
    if not any(isinstance(it, dict) and it.get("image") for it in s["items"]):
        return _s_alt5(c, s)
    bg = sec_bg(s)
    rows = ""
    for i, it in enumerate(s["items"]):
        text = R.item_html(c, it, bg)
        im = it.get("image")
        if not im:
            rows += f'<tr><td style="padding:0 0 18px 0;">{text}</td></tr>'
            continue
        pic = c.tag(c.photo(im, 176, 176, im.get("shape") or "circle", 7 + i), 176, 176, im.get("alt", ""), "margin:0 auto;")
        side = im.get("side") or ("left" if i % 2 == 0 else "right")
        inner = two_col(pic, text, 34, 62) if side == "left" else two_col(text, pic, 62, 34)
        rows += f'<tr><td style="padding:0 0 16px 0;">{inner}</td></tr>'
    return wrap(c, f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>', bg)


def _grid(cells, per_row, c, stack_mobile=False):
    out = ""
    for i in range(0, len(cells), per_row):
        chunk = cells[i:i + per_row]
        w = int(100 / per_row)
        tds = "".join(f'<td align="center" valign="top" width="{w}%" style="padding:0 6px 16px 6px;">{x}</td>' for x in chunk)
        tds += "".join(f'<td width="{w}%">&nbsp;</td>' for _ in range(per_row - len(chunk)))
        out += f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>{tds}</tr></table>'
    return out


def _find_asset_file(c, art):
    a = c.by_id.get(art)
    if a and a.get("file"):
        return a["file"] if os.path.isabs(a["file"]) or not c.asset_dir else os.path.join(c.asset_dir, a["file"])
    return None


def s_portraits(c, s):
    bg = sec_bg(s)
    bgc, ink, muted, lab, _ = c.colors(bg)
    cells = []
    for i, it in enumerate(s["items"]):
        f = _find_asset_file(c, it.get("art"))
        img = art6.compose("gradient", "circle", 220, 220, c.pal, i, f) if f else art6.monogram(it["name"], 220, c.pal, i)
        pic = c.tag(img, 110, 110, it["name"], "margin:0 auto 8px auto;")
        cells.append(pic + f'<div style="font-family:{SANS};font-size:14px;font-weight:bold;line-height:1.3;color:{ink};">{E(it["name"])}</div>'
                     + (f'<div style="font-family:{SANS};font-size:12px;line-height:1.4;color:{muted};padding-top:2px;">{E(it.get("title"))}</div>' if it.get("title") else ""))
    inner = (H(c, s["heading"], 22, ink, "center", 16, cls="h2") if s.get("heading") else "") + _grid(cells, min(4, len(cells)), c)
    return wrap(c, inner, bg)


def s_logos(c, s):
    bg = sec_bg(s)
    bgc, ink, muted, lab, _ = c.colors(bg)
    cells = []
    for i, it in enumerate(s["items"]):
        f = _find_asset_file(c, it.get("art"))
        img = art6.compose("gradient", "circle", 200, 200, c.pal, i, f) if f else art6.wordmark(it["name"], 200, 200, c.pal)
        cells.append(c.tag(img, 100, 100, it["name"], "margin:0 auto;"))
    inner = (H(c, s["heading"], 20, ink, "center", 16, cls="h2") if s.get("heading") else "") + _grid(cells, 3, c)
    return wrap(c, inner, bg)


def s_tiles(c, s):
    bg = sec_bg(s)
    bgc, ink, muted, lab, _ = c.colors(bg)
    cells = []
    for i, it in enumerate(s["items"]):
        pic = c.tag(c.photo({"art": it["art"]}, 128, 128, it.get("shape") or "rounded", 11 + i), 128, 128, it.get("caption", ""), "margin:0 auto 8px auto;")
        cells.append(pic + (f'<div style="font-family:{SANS};font-size:13px;line-height:1.4;color:{ink};">{E(it.get("caption"))}</div>' if it.get("caption") else ""))
    inner = (H(c, s["heading"], 22, ink, "center", 16, cls="h2") if s.get("heading") else "") + _grid(cells, min(4, len(cells)), c)
    return wrap(c, inner, bg)


NEW = {"hero": s_hero, "text": s_text, "alternating": s_alternating, "portraits": s_portraits, "logos": s_logos, "tiles": s_tiles}


def _with_edge(fn):
    def go(c, s):
        out = fn(c, s)
        e = s.get("edge")
        if e and e != "flat":
            top = c.colors(sec_bg(s))[0]
            nb = c.nextbg.get(id(s))
            bottom = c.colors(nb)[0] if nb else (("#0b1220" if c.dark_page else c.page))
            img = art6.edge_strip(e, 1200, 90, top, bottom)
            out += f'<tr><td bgcolor="{bottom}" style="background:{bottom};padding:0;line-height:0;font-size:0;">{c.tag(img, 600, 45, "", "")}</td></tr>'
        return out
    return go


for _t, _f in list(R.RENDER.items()):
    R.RENDER[_t] = _with_edge(NEW.get(_t, _f))
for _t in ("portraits", "logos", "tiles"):
    R.RENDER[_t] = _with_edge(NEW[_t])
R.Ctx = Ctx6


def render6(spec, brief, asset_dir=None, asset_base="assets/", inline=False):
    import copy
    spec = copy.deepcopy(spec)
    for s in spec["sections"]:
        for _k in ("agenda", "zones"):
            if isinstance(s.get(_k), str): s[_k] = [s[_k]]
        if s["type"] == "hero" and not s.get("bg") and s.get("variant") in ("split", "scene"):
            s["bg"] = "primary"
    _STATE.update({"dir": asset_dir, "base": asset_base, "inline": inline, "em": None, "chip": False})
    doc, notes = R.render2(spec, brief)
    return doc, notes, _STATE["c"].assets
