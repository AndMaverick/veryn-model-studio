"""Deterministic renderer v2: composable sections. Standard library only.
render2(spec, brief) -> (html, notes). spec has passed email_spec2.check_schema.
Outlook-oriented: table layout, inline CSS plus bgcolor attributes, MSO ghost table, VML bulletproof buttons, hidden preheader,
role=presentation, no flex/grid/JS/SVG, 620px stacking media query. URLs, brand and footer come only from the brief.
The 'mock' visuals are UI sketches built from table cells; they are illustrations, not real screenshots."""
import html

E = lambda s: html.escape(s or "", quote=True)
SANS = "Arial,Helvetica,sans-serif"
MONO = "'SFMono-Regular',Menlo,Consolas,'Courier New',monospace"
SERIF = "Georgia,'Times New Roman',serif"
INK, MUTED = "#1f2937", "#5b6472"
PAGE = {"light": "#f4f5f7", "warm": "#f6f1ea", "cool": "#eef3f8", "dark": "#0f172a"}
RAD = {"square": 0, "soft": 6, "round": 14}
PADS = {"compact": (24, 22), "comfortable": (32, 30), "airy": (40, 40)}  # horizontal, vertical


def _rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(t):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(x)))) for x in t)


def _lum(h):
    f = lambda c: (c / 255) / 12.92 if c / 255 <= 0.03928 else (((c / 255) + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(h)
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def mix(a, b, t):
    x, y = _rgb(a), _rgb(b)
    return _hex(tuple(x[i] * t + y[i] * (1 - t) for i in range(3)))


def darken(h, bg, target=4.6):
    r = _rgb(h)
    for _ in range(40):
        if ratio(_hex(r), bg) >= target:
            break
        r = tuple(x * 0.92 for x in r)
    return _hex(r)


def lighten(h, bg, target=4.6):
    for t in [i / 20 for i in range(0, 21)]:
        c = mix("#ffffff", h, 1 - t) if False else mix(h, "#ffffff", t)
        if ratio(c, bg) >= target:
            return c
    return "#ffffff"


def on(bg):
    return "#ffffff" if ratio("#ffffff", bg) >= ratio("#111827", bg) else "#111827"


class Ctx:
    def __init__(self, spec, brief):
        th = spec["theme"]
        self.th, self.brief = th, brief
        self.primary = darken(th["primary"], "#ffffff", 4.6)
        self.accent = th["accent"]
        self.page = PAGE[th["page"]]
        self.dk = th["page"] == "dark"
        self.dark = "#111827"
        self.card = "#ffffff" if th["surface"] == "white" else mix(self.primary, "#ffffff", 0.05)
        self.tint = mix(self.primary, "#ffffff", 0.09)
        self.ink, self.muted, self.line = INK, MUTED, "#e5e7eb"
        self.lab = self.primary
        if self.dk:
            # dark page theme: every neutral surface becomes dark so no white strips appear
            self.card = self.dark
            self.tint = mix("#ffffff", self.dark, 0.10)
            self.ink, self.muted, self.line = "#f9fafb", "#9ca3af", "#374151"
            self.lab = self.accent if ratio(self.accent, self.dark) >= 4.5 else lighten(th["primary"], self.dark)
        self.rad = RAD[th["corners"]]
        self.P, self.V = PADS[th["density"]]
        self.hfont = {"sans": SANS, "mono": MONO}.get(th["font"], SERIF)
        self.bfont = SERIF if th["font"] == "editorial" else SANS
        self.bsize = 17 if th["font"] == "editorial" else 16
        self.align = th["align"]
        self.url = brief["cta"]["url"]
        self.urls = {brief["cta"]["label"].strip().lower(): brief["cta"]["url"]}
        for l in brief.get("block_links", []) or []:
            self.urls[l["label"].strip().lower()] = l["url"]
        sec = brief.get("secondary_cta")
        if sec:
            self.urls[sec["label"].strip().lower()] = sec["url"]
        self.cta_primary = spec["cta"]["primary"]
        self.cta_secondary = spec["cta"].get("secondary") if sec else None
        self.sec_url = sec["url"] if sec else None
        self.notes = []

    def colors(self, bg):
        """returns (bg_hex, ink, muted, label_color, border) for a section background key"""
        if bg == "primary":
            return self.primary, "#ffffff", mix("#ffffff", self.primary, 0.82), "#ffffff", mix("#ffffff", self.primary, 0.3)
        if bg == "accent":
            i = on(self.accent)
            return self.accent, i, i, i, mix(i, self.accent, 0.3)
        if bg == "dark":
            lab = self.accent if ratio(self.accent, self.dark) >= 4.5 else "#ffffff"
            return self.dark, "#f9fafb", "#9ca3af", lab, "#374151"
        if bg == "tint":
            return self.tint, self.ink, self.muted, self.lab, (self.line if self.dk else mix(self.primary, "#ffffff", 0.25))
        return self.card, self.ink, self.muted, self.lab, self.line


def button(c, url, label, bg_section, secondary=False):
    """VML for Outlook desktop, padded anchor elsewhere. Colors adapt to the section background."""
    sec_bg = c.colors(bg_section)[0]
    style = c.th["button"]
    base, txt = {"primary": ("#ffffff", c.primary), "dark": ("#ffffff", "#111827"), "accent": (on(c.accent), c.accent)}.get(bg_section, (c.accent, on(c.accent)) if c.dk else (c.primary, "#ffffff"))
    if secondary or style == "outline":
        fill, fg, stroke = sec_bg, base, base
    else:
        fill, fg, stroke = base, txt, base
    pill = style == "pill"
    rad = 999 if pill else c.rad
    arc = 50 if pill else (int(c.rad / 24 * 100) if c.rad else 0)
    lab, u = E(label), E(url)
    w = max(200, min(320, 9 * len(label) + 70))
    vml = (f'<!--[if mso]><v:roundrect xmlns:v="urn:schemas-microsoft-com:vml" xmlns:w="urn:schemas-microsoft-com:office:word" href="{u}" '
           f'style="height:48px;v-text-anchor:middle;width:{w}px;" arcsize="{arc}%" strokecolor="{stroke}" strokeweight="2px" fillcolor="{fill}">'
           f'<w:anchorlock/><center style="color:{fg};font-family:{SANS};font-size:16px;font-weight:bold;">{lab}</center></v:roundrect><![endif]-->')
    a = (f'<!--[if !mso]><!--><a href="{u}" class="btn" style="background:{fill};border:2px solid {stroke};border-radius:{rad}px;color:{fg};display:inline-block;'
         f'font-family:{SANS};font-size:16px;font-weight:bold;line-height:20px;padding:12px 28px;text-decoration:none;text-align:center;mso-hide:all;">{lab}</a><!--<![endif]-->')
    return vml + a


def btn_block(c, bg, align="left", with_secondary=False):
    out = button(c, c.url, c.cta_primary, bg)
    if with_secondary and c.cta_secondary:
        out += f'<span style="display:inline-block;width:12px;">&nbsp;</span>' + button(c, c.sec_url, c.cta_secondary, bg, secondary=True)
    return f'<div style="padding-top:6px;text-align:{align};">{out}</div>'


def wrap(c, inner, bg="none", vpad=None, hpad=None):
    bgc = c.colors(bg)[0]
    v = (int(c.V * 0.62) if bg == "none" else c.V) if vpad is None else vpad
    p = c.P if hpad is None else hpad
    return f'<tr><td class="px" bgcolor="{bgc}" style="background:{bgc};padding:{v}px {p}px;">{inner}</td></tr>'


def H(c, text, size, color, align="left", mb=10, weight="bold", cls="h"):
    return (f'<div class="{cls}" style="font-family:{c.hfont};font-size:{size}px;line-height:1.2;font-weight:{weight};color:{color};text-align:{align};'
            f'padding:0 0 {mb}px 0;">{E(text)}</div>')


def Pg(c, text, color, size=None, align="left", mb=10, weight="normal"):
    if not text:
        return ""
    return (f'<div style="font-family:{c.bfont};font-size:{size or c.bsize}px;line-height:1.55;color:{color};text-align:{align};padding:0 0 {mb}px 0;'
            f'font-weight:{weight};">{E(text)}</div>')


def eyebrow(c, text, color, align="left"):
    if not text:
        return ""
    return (f'<div style="font-family:{SANS};font-size:12px;font-weight:bold;letter-spacing:1px;text-transform:uppercase;color:{color};'
            f'text-align:{align};padding:0 0 8px 0;">{E(text)}</div>')


def link(c, label, color, url_label=None):
    if not label:
        return ""
    u = c.urls.get(label.strip().lower(), c.url)
    return f'<div style="padding-top:6px;"><a href="{E(u)}" style="font-family:{SANS};font-size:14px;font-weight:bold;color:{color};text-decoration:underline;">{E(label)}</a></div>'


def item_html(c, it, bg, num=None):
    _, ink, muted, lab, _ = c.colors(bg)
    out = ""
    if it.get("label"):
        out += f'<div style="font-family:{SANS};font-size:12px;font-weight:bold;letter-spacing:.8px;text-transform:uppercase;color:{lab};">{E(it["label"])}</div>'
    out += H(c, it["title"], 18, ink, mb=4, cls="h3")
    out += Pg(c, it.get("body"), ink, 15, mb=2)
    out += link(c, it.get("link"), lab)
    return out


def cols(c, cells, widths=None, bgs=None):
    """equal columns with 12px gutters that stack on mobile. cells: list of html"""
    n = len(cells)
    gutter = 12
    w = int((100 - (n - 1) * 3) / n)
    row = ""
    for i, h in enumerate(cells):
        row += f'<td class="stack" width="{w}%" valign="top" height="100%" style="padding:0 0 12px 0;height:100%;">{h}</td>'
        if i < n - 1:
            row += f'<td class="gap" width="3%" style="font-size:1px;line-height:1px;">&nbsp;</td>'
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>{row}</tr></table>'


def cards_row(c, inners, bg, featured=None, ncols=None):
    """Equal-height cards: each card is the table cell itself, so cells in a row stretch together in every client. Gutters are separate cells hidden on mobile."""
    sec_bg, _, _, _, border = c.colors(bg)
    fill = c.tint if bg in ("none",) else (mix("#ffffff", sec_bg, 0.12) if bg in ("primary", "dark", "accent") else (c.card if c.dk else "#ffffff"))
    n = ncols or len(inners)
    w = int((100 - (n - 1) * 3) / n)
    row = ""
    for i in range(n):
        if i < len(inners):
            ft = bool(featured and featured[i])
            b = f"2px solid {c.primary}" if ft else f"1px solid {border}"
            top = f"border-top:4px solid {c.accent if bg != 'accent' else '#ffffff'};"
            row += (f'<td class="stack" width="{w}%" valign="top" bgcolor="{fill}" style="background:{fill};border:{b};{top}border-radius:{c.rad}px;padding:16px;margin-bottom:12px;">{inners[i]}</td>')
        else:
            row += f'<td class="gap" width="{w}%">&nbsp;</td>'
        if i < n - 1:
            row += '<td class="gap" width="3%" style="font-size:1px;line-height:1px;">&nbsp;</td>'
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>{row}</tr></table>'
            f'<div style="height:12px;line-height:12px;font-size:1px;">&nbsp;</div>')


def card_box(c, inner, bg, featured=False):
    sec_bg, _, _, _, border = c.colors(bg)
    fill = c.tint if bg in ("none",) else (mix("#ffffff", sec_bg, 0.12) if bg in ("primary", "dark", "accent") else (c.card if c.dk else "#ffffff"))
    b = f"2px solid {c.primary}" if featured else f"1px solid {border}"
    top = f"border-top:4px solid {c.accent if bg != 'accent' else '#ffffff'};"
    return (f'<table role="presentation" width="100%" height="100%" cellpadding="0" cellspacing="0" border="0" style="height:100%;"><tr><td valign="top" height="100%" bgcolor="{fill}" '
            f'style="background:{fill};border:{b};{top}border-radius:{c.rad}px;padding:16px;height:100%;">{inner}</td></tr></table>')


# ----------------------------------------------------------------------------- sections
def s_hero(c, s):
    v = s["variant"]
    bg = s.get("bg") or {"band": "primary", "banner": "tint", "poster": "primary"}.get(v, "none")
    _, ink, muted, lab, _ = c.colors(bg)
    al = "center" if (v in ("banner", "poster") or (c.align == "center" and v != "stat")) else "left"
    size = {"text": 32, "band": 32, "banner": 38, "stat": 30, "minimal": 24, "poster": 46}[v]
    head = eyebrow(c, s.get("eyebrow"), lab, al) + H(c, s["headline"], size, ink, al, 12, cls="h1") + Pg(c, s.get("sub"), muted if bg in ("none", "tint") else ink, 17, al, 14)
    btn = btn_block(c, bg, al, True) if s.get("button") else ""
    if v == "stat" and isinstance(s.get("stat"), dict):
        st = s["stat"]
        tile_bg = c.accent if bg != "accent" else "#ffffff"
        tile = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td align="center" bgcolor="{tile_bg}" '
                f'style="background:{tile_bg};border-radius:{c.rad}px;padding:22px 12px;font-family:{SANS};color:{on(tile_bg)};">'
                f'<div style="font-family:{c.hfont};font-size:44px;line-height:1.1;font-weight:bold;">{E(st["value"])}</div>'
                f'<div style="font-size:14px;padding-top:4px;">{E(st.get("label"))}</div></td></tr></table>')
        two = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
               f'<td class="stack" width="62%" valign="middle" style="padding:0 0 12px 0;">{head}{btn}</td><td class="gap" width="4%">&nbsp;</td>'
               f'<td class="stack" width="34%" valign="middle" style="padding:0 0 12px 0;">{tile}</td></tr></table>')
        return wrap(c, two, bg)
    if v == "poster":
        rule = (f'<table role="presentation" align="center" cellpadding="0" cellspacing="0" border="0"><tr><td width="56" height="4" bgcolor="{c.accent}" '
                f'style="width:56px;height:4px;background:{c.accent};font-size:1px;line-height:4px;">&nbsp;</td></tr></table><div style="font-size:1px;line-height:18px;">&nbsp;</div>')
        stat = ""
        if isinstance(s.get("stat"), dict) and s["stat"].get("value"):
            st = s["stat"]
            stat = (f'<div style="font-family:{c.hfont};font-size:64px;line-height:1.05;font-weight:bold;color:{ink};padding:6px 0 2px 0;text-align:center;">{E(st["value"])}</div>'
                    f'<div style="font-family:{SANS};font-size:14px;letter-spacing:1px;text-transform:uppercase;color:{muted if bg in ("none","tint") else ink};text-align:center;padding-bottom:14px;">{E(st.get("label"))}</div>')
        return wrap(c, rule + head + stat + btn, bg, int(c.V * 1.8))
    vp = {"minimal": int(c.V * 0.6), "banner": int(c.V * 1.5)}.get(v)
    return wrap(c, head + btn, bg, vp)


def s_text(c, s):
    bg = s.get("bg") or "none"
    _, ink, muted, lab, _ = c.colors(bg)
    al = "center" if c.align == "center" else "left"
    inner = (H(c, s["heading"], 22, ink, al, 8, cls="h2") if s.get("heading") else "") + Pg(c, s["body"], ink, None, al, 0)
    return wrap(c, inner, bg)


def s_cards(c, s):
    bg = s.get("bg") or "none"
    _, ink, _, lab, _ = c.colors(bg)
    items, n = s["items"], s["cols"]
    inner = H(c, s["heading"], 22, ink, mb=14, cls="h2") if s.get("heading") else ""
    for i in range(0, len(items), n):
        chunk = items[i:i + n]
        inner += cards_row(c, [item_html(c, it, "none" if bg in ("none",) else bg) for it in chunk], bg, ncols=n if len(items) > n else len(chunk))
    return wrap(c, inner, bg)


def visual_mock(c, idx):
    bars = ""
    for w in (78, 54, 66):
        bars += (f'<tr><td style="padding:4px 0;"><table role="presentation" width="{w}%" cellpadding="0" cellspacing="0" border="0"><tr>'
                 f'<td height="8" bgcolor="{mix(c.primary, "#ffffff", 0.35)}" style="background:{mix(c.primary, "#ffffff", 0.35)};height:8px;line-height:8px;font-size:1px;border-radius:4px;">&nbsp;</td></tr></table></td></tr>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="{c.tint}" '
            f'style="background:{c.tint};border:1px solid {mix(c.primary, "#ffffff", 0.25)};border-top:4px solid {c.accent};border-radius:{c.rad}px;padding:14px;">'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{bars}</table></td></tr></table>')


def visual_number(c, idx):
    """A solid accent tile with two white bars. Decorative only; it carries no number so it cannot imply a count or rank."""
    bar = lambda w: (f'<table role="presentation" width="{w}%" cellpadding="0" cellspacing="0" border="0"><tr><td height="8" bgcolor="#ffffff" '
                     f'style="background:#ffffff;height:8px;line-height:8px;font-size:1px;border-radius:4px;">&nbsp;</td></tr></table>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="{c.primary}" '
            f'style="background:{c.primary};border-radius:{c.rad}px;padding:20px 16px;">{bar(70)}<div style="font-size:1px;line-height:10px;">&nbsp;</div>{bar(45)}</td></tr></table>')


def s_alternating(c, s):
    bg = s.get("bg") or "none"
    _, ink, _, lab, _ = c.colors(bg)
    rows = ""
    for i, it in enumerate(s["items"]):
        vis = it.get("visual", "none")
        text = item_html(c, it, bg)
        if vis == "none":
            rows += f'<tr><td style="padding:0 0 18px 0;">{text}</td></tr>'
            continue
        v = visual_mock(c, i) if vis == "mock" else visual_number(c, i)
        vc = f'<td class="stack" width="36%" valign="middle" style="padding:0 0 12px 0;">{v}</td>'
        tc = f'<td class="stack" width="60%" valign="middle" style="padding:0 0 12px 0;">{text}</td>'
        gap = '<td class="gap" width="4%">&nbsp;</td>'
        order = (tc + gap + vc) if i % 2 else (vc + gap + tc)
        rows += (f'<tr><td style="padding:0 0 14px 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>{order}</tr></table></td></tr>')
    return wrap(c, f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>', bg)


def s_stats(c, s):
    bg = s.get("bg") or "none"
    _, ink, muted, lab, _ = c.colors(bg)
    inner = H(c, s["heading"], 22, ink, mb=14, cls="h2") if s.get("heading") else ""
    cells = [(f'<div style="font-family:{c.hfont};font-size:38px;line-height:1.1;font-weight:bold;color:{lab if (bg != "none" or c.dk) else c.primary};">{E(it["value"])}</div>'
              f'<div style="font-family:{SANS};font-size:14px;line-height:1.4;color:{muted};padding-top:4px;">{E(it["label"])}</div>') for it in s["items"][:4]]
    return wrap(c, inner + cols(c, cells), bg)


def s_quote(c, s):
    bg = s.get("bg") or "tint"
    _, ink, muted, lab, _ = c.colors(bg)
    inner = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td width="6" bgcolor="{c.accent}" style="background:{c.accent};width:6px;">&nbsp;</td>'
             f'<td style="padding:4px 0 4px 18px;"><div style="font-family:{SERIF};font-size:21px;line-height:1.45;font-style:italic;color:{ink};padding-bottom:10px;">&ldquo;{E(s["text"])}&rdquo;</div>'
             f'<div style="font-family:{SANS};font-size:14px;font-weight:bold;color:{muted};">{E(s["who"])}</div></td></tr></table>')
    return wrap(c, inner, bg)


import re as _re
_MON = r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
_DATE_RE = _re.compile(r"^(?:(?P<dow>[A-Za-z]+),?\s+)?" + _MON + r"\.?\s+(?P<day>\d{1,2})(?:,?\s+(?P<year>\d{4}))?$")


def date_tile(c, date, bg):
    """Calendar tile for a date like 'Wednesday, December 2, 2026'. Returns '' when the text is not a single plain date (then the plain panel is used)."""
    m = _DATE_RE.match((date or "").strip())
    if not m:
        return ""
    mon = m.group(2)[:3].upper(); day = m.group("day")
    tile = c.accent if bg != "accent" else "#ffffff"
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="84"><tr><td align="center" bgcolor="{c.primary}" style="background:{c.primary};color:{on(c.primary)};'
            f'font-family:{SANS};font-size:13px;font-weight:bold;letter-spacing:1.5px;padding:6px 0;border-radius:{c.rad}px {c.rad}px 0 0;">{E(mon)}</td></tr>'
            f'<tr><td align="center" bgcolor="{tile}" style="background:{tile};color:{on(tile)};font-family:{c.hfont};font-size:40px;font-weight:bold;line-height:1.1;padding:8px 0 10px 0;border-radius:0 0 {c.rad}px {c.rad}px;">{E(day)}</td></tr></table>')


def s_event(c, s):
    bg = s.get("bg") or "tint"
    _, ink, muted, lab, border = c.colors(bg)
    zones = "".join(f'<div style="font-size:14px;color:{muted};">{E(z)}</div>' for z in s.get("zones") or [])
    tm = f'<div style="font-size:18px;color:{ink};padding-top:4px;">{E(s["time"])}</div>' if s.get("time") else ""
    loc = f'<div style="font-size:16px;color:{ink};padding-top:4px;">{E(s["location"])}</div>' if s.get("location") else ""
    fmt = f'<div style="font-size:15px;color:{ink};padding-top:6px;">{E(s["format"])}</div>' if s.get("format") else ""
    spk = f'<div style="font-size:14px;color:{muted};padding-top:6px;">{E(s["speaker"])}</div>' if s.get("speaker") else ""
    tile = date_tile(c, s["date"], bg)
    if tile:
        yr = _DATE_RE.match(s["date"].strip()).group("year")
        panel = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td valign="top" width="100" style="width:100px;padding:0 16px 0 0;">{tile}</td>'
                 f'<td valign="top" style="padding:2px 0 0 0;font-family:{SANS};"><div style="font-family:{c.hfont};font-size:22px;font-weight:bold;color:{ink};line-height:1.25;">{E(s["date"])}</div>'
                 f'{tm}{loc}{zones}{fmt}{spk}</td></tr></table>')
    else:
        panel = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td width="6" bgcolor="{c.accent}" style="background:{c.accent};width:6px;">&nbsp;</td>'
             f'<td style="padding:6px 0 6px 18px;font-family:{SANS};"><div style="font-family:{c.hfont};font-size:24px;font-weight:bold;color:{ink};line-height:1.2;">{E(s["date"])}</div>'
             f'{tm}{loc}{zones}{fmt}{spk}</td></tr></table>')
    ag = ""
    if s.get("agenda"):
        rows = "".join(f'<tr><td width="28" valign="top" style="font-family:{SANS};font-size:15px;font-weight:bold;color:{lab};padding:8px 0 0 0;">{i + 1}.</td>'
                       f'<td style="font-family:{c.bfont};font-size:16px;color:{ink};padding:8px 0 0 0;line-height:1.45;">{E(a)}</td></tr>' for i, a in enumerate(s["agenda"]))
        ag = f'<div style="padding-top:16px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table></div>'
    return wrap(c, panel + ag, bg)


def s_pricing(c, s):
    bg = s.get("bg") or "none"
    _, ink, muted, lab, border = c.colors(bg)
    cells = []; feats = []
    for it in s["items"][:3]:
        feat = bool(it.get("featured")); feats.append(feat)
        inner = (f'<div style="font-family:{SANS};font-size:13px;font-weight:bold;letter-spacing:.8px;text-transform:uppercase;color:{lab if (bg != "none" or c.dk) else c.primary};">{E(it["name"])}</div>'
                 f'<div style="font-family:{c.hfont};font-size:30px;font-weight:bold;color:{ink};padding:4px 0;">{E(it["price"])}</div>'
                 f'<div style="font-family:{SANS};font-size:14px;color:{muted};line-height:1.4;">{E(it.get("note"))}</div>')
        cells.append(inner)
    foot = Pg(c, s.get("footnote"), muted, 13, mb=0) if s.get("footnote") else ""
    return wrap(c, cards_row(c, cells, bg, featured=feats) + foot, bg)


def s_offer(c, s):
    bg = s.get("bg") or "accent"
    _, ink, muted, lab, _ = c.colors(bg)
    inner = ((f'<div style="font-family:{SANS};font-size:13px;font-weight:bold;letter-spacing:1px;text-transform:uppercase;color:{ink};text-align:center;">{E(s["label"])}</div>' if s.get("label") else "")
             + f'<div style="font-family:{c.hfont};font-size:56px;line-height:1.1;font-weight:bold;color:{ink};text-align:center;padding:4px 0;">{E(s["value"])}</div>'
             + (f'<div style="font-family:{SANS};font-size:16px;color:{ink};text-align:center;">{E(s["note"])}</div>' if s.get("note") else "")
             + (f'<div style="font-family:{SANS};font-size:14px;font-weight:bold;color:{ink};text-align:center;padding-top:12px;border-top:1px solid {mix(ink, c.colors(bg)[0], 0.3)};margin-top:12px;">{E(s["deadline"])}</div>' if s.get("deadline") else ""))
    return wrap(c, inner, bg)


def s_steps(c, s):
    bg = s.get("bg") or "none"
    _, ink, muted, lab, _ = c.colors(bg)
    circ = (c.accent if c.dk else c.primary) if bg in ("none", "tint") else ("#ffffff" if bg in ("primary", "dark") else on(c.accent))
    circ_ink = on(circ)
    rows = ""
    for i, it in enumerate(s["items"]):
        rows += (f'<tr><td width="48" valign="top" style="padding:0 0 16px 0;"><table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
                 f'<td align="center" width="34" height="34" bgcolor="{circ}" style="width:34px;height:34px;background:{circ};border-radius:17px;color:{circ_ink};font-family:{SANS};font-size:16px;font-weight:bold;">{i + 1}</td></tr></table></td>'
                 f'<td valign="top" style="padding:0 0 16px 0;">{H(c, it["title"], 18, ink, mb=3, cls="h3")}{Pg(c, it.get("body"), ink, 15, mb=0)}</td></tr>')
    inner = (H(c, s["heading"], 22, ink, mb=14, cls="h2") if s.get("heading") else "") + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>'
    return wrap(c, inner, bg)


def s_list(c, s):
    bg = s.get("bg") or "none"
    _, ink, muted, lab, _ = c.colors(bg)
    rows = "".join(f'<tr><td width="20" valign="top" style="font-family:{SANS};font-size:16px;color:{lab};padding:4px 0;">&bull;</td><td style="font-family:{c.bfont};font-size:{c.bsize}px;line-height:1.5;color:{ink};padding:4px 0;">{E(x)}</td></tr>' for x in s["items"])
    inner = (H(c, s["heading"], 22, ink, mb=10, cls="h2") if s.get("heading") else "") + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>'
    return wrap(c, inner, bg)


def s_callout(c, s):
    bg = s.get("bg") or "none"
    tone = ({"info": (c.tint, c.lab), "warn": ("#3b2a14", "#fdba74"), "good": ("#12301f", "#86efac")} if c.dk else {"info": (c.tint, c.primary), "warn": ("#fff7ed", "#c2410c"), "good": ("#f0fdf4", "#15803d")})[s["tone"]]
    inner = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="{tone[0]}" style="background:{tone[0]};border-left:5px solid {tone[1]};'
             f'border-radius:{c.rad}px;padding:14px 16px;font-family:{c.bfont};font-size:15px;line-height:1.5;color:{c.ink};">{E(s["text"])}</td></tr></table>')
    return wrap(c, inner, bg, vpad=int(c.V * 0.5))


def _num(t):
    import re
    m = re.search(r"\d[\d,]*\.?\d*", t or "")
    try:
        return float(m.group(0).replace(",", "")) if m else None
    except Exception:
        return None


def mock_extra(c, s, bg, kind):
    """Presentational UI sketches built from table cells. chart: bars sized by the first number in each row's state (equal if none); window: app frame with a
    highlighted first row; timeline: dated steps down a rail. They are illustrations from the spec's own text, never real screenshots or measurements."""
    rows = s["rows"]
    title = (f'<div style="font-family:{SANS};font-size:12px;font-weight:bold;letter-spacing:.8px;text-transform:uppercase;color:{c.lab};padding-bottom:10px;">{E(s.get("title"))}</div>') if s.get("title") else ""
    if kind == "chart":
        vals = [_num(r.get("state")) for r in rows]
        mx = max([v for v in vals if v] or [1])
        out = ""
        for r, v in zip(rows, vals):
            w = max(8, int(100 * v / mx)) if v else 60
            out += (f'<tr><td style="padding:6px 0 2px 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
                    f'<td style="font-family:{SANS};font-size:14px;color:{c.ink};">{E(r["label"])}</td>'
                    f'<td align="right" style="font-family:{SANS};font-size:14px;color:{c.muted};">{E(r.get("state"))}</td></tr></table></td></tr>'
                    f'<tr><td style="padding:0 0 6px 0;"><table role="presentation" width="{w}%" cellpadding="0" cellspacing="0" border="0"><tr><td height="12" bgcolor="{c.primary}" '
                    f'style="height:12px;background:{c.primary};border-radius:{min(c.rad, 6)}px;font-size:1px;line-height:12px;">&nbsp;</td></tr></table></td></tr>')
        box = f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{out}</table>'
        return wrap(c, title + box, bg, int(c.V * 0.8))
    if kind == "window":
        dots = "".join(f'<td width="10" height="10" bgcolor="{col}" style="width:10px;height:10px;background:{col};border-radius:5px;font-size:1px;line-height:1px;">&nbsp;</td><td width="6" style="font-size:1px;">&nbsp;</td>' for col in ("#f87171", "#fbbf24", "#34d399"))
        side = ""
        for i, r in enumerate(rows):
            on_ = i == 0
            sub = ' <span style="color:' + c.muted + ';font-size:12px;">' + E(r.get('state')) + '</span>' if r.get('state') else ''
            side += (f'<tr><td bgcolor="{c.tint if on_ else "#ffffff"}" style="background:{c.tint if on_ else "#ffffff"};padding:9px 12px;font-family:{SANS};font-size:14px;'
                     f'font-weight:{"bold" if on_ else "normal"};color:{c.lab if on_ else c.ink};border-left:3px solid {c.accent if on_ else "#ffffff"};">{E(r["label"])}'
                     f'{sub}</td></tr>')
        bar = (f'<tr><td bgcolor="#f3f4f6" style="background:#f3f4f6;padding:10px 12px;border-bottom:1px solid #e5e7eb;border-radius:{c.rad}px {c.rad}px 0 0;">'
               f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>{dots}<td style="padding-left:8px;font-family:{SANS};font-size:12px;color:#6b7280;">{E(s.get("title"))}</td></tr></table></td></tr>')
        box = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" style="background:#ffffff;border:1px solid #d1d5db;border-radius:{c.rad}px;">'
               f'{bar}<tr><td><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{side}</table></td></tr></table>')
        return wrap(c, box, bg, int(c.V * 0.7))
    out = ""
    for i, r in enumerate(rows):
        last = i == len(rows) - 1
        out += (f'<tr><td width="14" valign="top" style="padding:4px 0 0 0;"><table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td width="12" height="12" bgcolor="{c.accent}" '
                f'style="width:12px;height:12px;background:{c.accent};border-radius:6px;font-size:1px;line-height:1px;">&nbsp;</td></tr></table></td>'
                f'<td width="14" style="font-size:1px;">&nbsp;</td><td valign="top" style="padding:0 0 {0 if last else 18}px 0;border-left:0;">'
                f'<div style="font-family:{SANS};font-size:12px;font-weight:bold;letter-spacing:.8px;text-transform:uppercase;color:{c.lab};">{E(r.get("state"))}</div>'
                f'<div style="font-family:{c.bfont};font-size:16px;line-height:1.45;color:{c.ink};padding-top:2px;">{E(r["label"])}</div></td></tr>')
    return wrap(c, title + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{out}</table>', bg)


def s_mock(c, s):
    bg = s.get("bg") or "none"
    _, ink, muted, lab, border = c.colors(bg)
    kind = s["kind"]
    if kind in ("chart", "window", "timeline"):
        return mock_extra(c, s, bg, kind)
    rows = ""
    for r in s["rows"]:
        st = r.get("state", "")
        if kind == "toggle":
            is_on = st.strip().lower() in ("on", "enabled", "active", "yes")
            tr = c.accent if is_on else "#cbd5e1"
            knob = (f'<td width="14" height="14" bgcolor="#ffffff" style="width:14px;height:14px;background:#ffffff;border-radius:7px;font-size:1px;line-height:1px;">&nbsp;</td>')
            gap = '<td width="16" style="font-size:1px;">&nbsp;</td>'
            sw = (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="right"><tr><td width="40" height="22" bgcolor="{tr}" style="background:{tr};border-radius:11px;padding:0 4px;">'
                  f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%"><tr>{(gap + knob) if is_on else (knob + gap)}</tr></table></td></tr></table>')
            right = sw
        else:
            pill = f'<span style="font-family:{SANS};font-size:12px;font-weight:bold;color:{c.lab};background:{c.tint};padding:3px 9px;border-radius:10px;">{E(st)}</span>' if st else ""
            right = pill
        rows += (f'<tr><td style="padding:11px 14px;font-family:{SANS};font-size:15px;color:{c.ink};border-bottom:1px solid {c.line};">{E(r["label"])}</td>'
                 f'<td align="right" width="90" style="padding:11px 14px;border-bottom:1px solid #e5e7eb;">{right}</td></tr>')
    title = (f'<tr><td colspan="2" bgcolor="{c.tint}" style="background:{c.tint};padding:10px 14px;font-family:{SANS};font-size:12px;font-weight:bold;letter-spacing:.8px;text-transform:uppercase;color:{c.lab};'
             f'border-bottom:1px solid #e5e7eb;">{E(s.get("title"))}</td></tr>') if s.get("title") else ""
    box = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" style="background:#ffffff;border:1px solid #d1d5db;border-radius:{c.rad}px;">{title}{rows}</table>')
    return wrap(c, box, bg, vpad=int(c.V * 0.6))


def s_cta(c, s):
    v = s["variant"]
    if v == "banner":
        bg = s.get("bg") or "primary"
        _, ink, muted, lab, _ = c.colors(bg)
        inner = (H(c, s["headline"], 26, ink, "center", 14, cls="h2") if s.get("headline") else "") + btn_block(c, bg, "center", bool(s.get("secondary")))
        return wrap(c, f'<div style="text-align:center;">{inner}</div>', bg)
    bg = s.get("bg") or "none"
    _, ink, *_ = c.colors(bg)
    al = "center" if c.align == "center" else "left"
    inner = (H(c, s["headline"], 22, ink, al, 12, cls="h2") if s.get("headline") else "") + btn_block(c, bg, al, bool(s.get("secondary")))
    return wrap(c, inner, bg, vpad=int(c.V * 0.7))


def s_fine(c, s):
    return wrap(c, Pg(c, s["text"], c.muted, 12, mb=0), s.get("bg") or "none", vpad=int(c.V * 0.5))


RENDER = {"hero": s_hero, "text": s_text, "cards": s_cards, "alternating": s_alternating, "stats": s_stats, "quote": s_quote, "event": s_event,
          "pricing": s_pricing, "offer": s_offer, "steps": s_steps, "list": s_list, "callout": s_callout, "mock": s_mock, "cta": s_cta, "fine": s_fine}


def render2(spec, brief):
    c = Ctx(spec, brief)
    secs = spec["sections"]
    rows = ""
    has_btn = any(s["type"] == "cta" or (s["type"] == "hero" and s.get("button")) for s in secs)
    # brand header
    hdr_bg = "primary" if secs and secs[0]["type"] == "hero" and (secs[0].get("bg") or {"band": "primary"}.get(secs[0]["variant"])) == "primary" else "none"
    brand = E(brief["brand"])
    if hdr_bg == "primary":
        head = f'<tr><td class="px" bgcolor="{c.primary}" style="background:{c.primary};padding:18px {c.P}px 0 {c.P}px;font-family:{c.hfont};font-size:15px;font-weight:bold;letter-spacing:.6px;text-transform:uppercase;color:#ffffff;border-radius:{c.rad}px {c.rad}px 0 0;">{brand}</td></tr>'
    else:
        al = "center" if c.align == "center" else "left"
        head = f'<tr><td class="px" bgcolor="{c.card}" align="{al}" style="background:{c.card};padding:22px {c.P}px 0 {c.P}px;font-family:{c.hfont};font-size:15px;font-weight:bold;letter-spacing:.6px;text-transform:uppercase;color:{c.lab};border-top:4px solid {c.accent};border-radius:{c.rad}px {c.rad}px 0 0;">{brand}</td></tr>'
    for s in secs:
        rows += RENDER[s["type"]](c, s)
    if not has_btn:
        rows += s_cta(c, {"type": "cta", "variant": "button", "secondary": bool(c.cta_secondary)})
        c.notes.append("primary button section appended by renderer (spec had none)")
    foot_bg = "#0b1220" if spec["theme"]["page"] == "dark" else c.page
    foot_ink = "#9ca3af" if spec["theme"]["page"] == "dark" else MUTED
    f = brief["footer"]
    foot = (f'<tr><td class="px" bgcolor="{foot_bg}" style="background:{foot_bg};padding:22px {c.P}px;font-family:{SANS};font-size:12px;line-height:1.6;color:{foot_ink};border-radius:0 0 {c.rad}px {c.rad}px;">'
            f'{E(f["company"])}<br>{E(f["address"])}<br><a href="{E(f["unsubscribe_url"])}" style="color:{foot_ink};text-decoration:underline;">Unsubscribe</a></td></tr>')
    pre = E(spec["preheader"]) + "&#8199;&#847;" * 20
    doc = f"""<!DOCTYPE html>
<html lang="en" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="X-UA-Compatible" content="IE=edge">
<meta name="x-apple-disable-message-reformatting">
<title>{E(spec["subject"])}</title>
<!--[if mso]><xml><o:OfficeDocumentSettings><o:PixelsPerInch>96</o:PixelsPerInch></o:OfficeDocumentSettings></xml><![endif]-->
<style>
body{{margin:0;padding:0;width:100%!important;-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%;}}
table{{border-collapse:collapse;mso-table-lspace:0;mso-table-rspace:0;}}
img{{border:0;display:block;max-width:100%;}}
@media only screen and (max-width:620px){{
 .container{{width:100%!important;}}
 .px{{padding-left:20px!important;padding-right:20px!important;}}
 .h1{{font-size:26px!important;}}
 .h2{{font-size:21px!important;}}
 .stack{{display:block!important;width:100%!important;box-sizing:border-box;}}
 .gap{{display:none!important;width:0!important;}}
 .btn{{display:block!important;}}
}}
</style>
</head>
<body style="margin:0;padding:0;background:{c.page};" bgcolor="{c.page}">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;font-size:1px;line-height:1px;color:{c.page};opacity:0;">{pre}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{c.page}" style="background:{c.page};"><tr><td align="center" style="padding:24px 12px;">
<!--[if mso]><table role="presentation" width="600" align="center" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]-->
<table role="presentation" class="container" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{c.card}" style="max-width:600px;background:{c.card};border-radius:{c.rad}px;">
{head}
{rows}
{foot}
</table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table>
</body>
</html>
"""
    return doc, c.notes
