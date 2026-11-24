"""Image engine for email renderer 6. Pillow only.
Emails cannot rely on CSS shapes (Outlook ignores border-radius on images and has no clip-path), so shapes are baked into PNG files.
Every image is made from: (a) a real asset file supplied with the brief, or (b) procedural brand-coloured art, then masked into a shape.
Nothing here invents content: procedural art is decoration; portraits without a supplied photo become monogram avatars; logos without a file become wordmarks."""
import io, math, random, hashlib, os
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter

SS = 3  # supersample factor for antialiasing
SHAPES = ["plain", "rounded", "circle", "blob", "arch", "tv", "dither"]
ART_KINDS = ["gradient", "waves", "dots", "rings", "sunburst", "skyline", "mosaic", "petals", "network", "stripes"]
EDGES = ["flat", "curve", "dip", "wave", "slant"]


def _rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    a, b = _rgb(a) if isinstance(a, str) else a, _rgb(b) if isinstance(b, str) else b
    return tuple(int(round(a[i] * t + b[i] * (1 - t))) for i in range(3))


_FONTS = ["/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]


def font(size):
    for p in _FONTS:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default(size)


class Pal:
    def __init__(self, primary, accent, bg="#ffffff"):
        self.primary, self.accent, self.bg = primary, accent, bg
        self.light = _mix(primary, "#ffffff", 0.25)
        self.pale = _mix(primary, "#ffffff", 0.12)
        self.deep = _mix(primary, "#000000", 0.7)
        self.acc2 = _mix(accent, "#ffffff", 0.55)


# ------------------------------------------------------------------ masks
def blob_mask(w, h, seed):
    r = random.Random(seed)
    n = 7
    radii = [0.78 + 0.22 * r.random() for _ in range(n)]
    pts = []
    for i in range(360):
        a = i / 360 * 2 * math.pi
        t = i / 360 * n
        k = int(t) % n
        f = t - int(t)
        f = (1 - math.cos(f * math.pi)) / 2
        rr = radii[k] * (1 - f) + radii[(k + 1) % n] * f
        pts.append((w / 2 + math.cos(a) * rr * w / 2, h / 2 + math.sin(a) * rr * h / 2))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def shape_mask(shape, w, h, seed=1):
    W, H = w * SS, h * SS
    if shape == "blob":
        m = blob_mask(W, H, seed)
    else:
        m = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(m)
        if shape == "circle":
            d.ellipse([0, 0, W - 1, H - 1], fill=255)
        elif shape == "arch":
            d.rounded_rectangle([0, 0, W - 1, H * 2], radius=W // 2, fill=255)
            m = m.crop((0, 0, W, H))
        elif shape in ("rounded", "dither", "tv"):
            rad = {"rounded": 34, "dither": 30, "tv": 46}[shape] * SS // 1
            d.rounded_rectangle([0, 0, W - 1, H - 1], radius=min(rad, min(W, H) // 2), fill=255)
        else:
            d.rectangle([0, 0, W, H], fill=255)
    return m.resize((w, h), Image.LANCZOS)


# ------------------------------------------------------------------ procedural art (RGB), brand coloured
def art_surface(kind, w, h, pal, seed=1):
    r = random.Random(seed)
    W, H = w * 2, h * 2
    base = Image.new("RGB", (W, H), pal.primary)
    d = ImageDraw.Draw(base)
    if kind == "gradient":
        for y in range(H):
            t = y / max(1, H - 1)
            d.line([(0, y), (W, y)], fill=_mix(pal.primary, pal.accent, 0.15 + 0.7 * t))
        d.ellipse([-W * 0.2, -H * 0.3, W * 0.7, H * 0.5], fill=_mix(pal.primary, pal.accent, 0.5))
        d.ellipse([W * 0.45, H * 0.45, W * 1.3, H * 1.3], fill=_mix(pal.deep, pal.primary, 0.5))
    elif kind == "waves":
        d.rectangle([0, 0, W, H], fill=pal.deep)
        for i in range(6):
            col = _mix(pal.primary, pal.accent, 1 - i / 6)
            ph, amp, y0 = r.random() * 6, H * (0.05 + 0.02 * i), H * (0.25 + i * 0.13)
            pts = [(x, y0 + math.sin(x / W * 5 + ph + i) * amp) for x in range(0, W + 8, 8)] + [(W, H), (0, H)]
            d.polygon(pts, fill=col)
    elif kind == "dots":
        d.rectangle([0, 0, W, H], fill=pal.primary)
        step = max(18, W // 22)
        for gy in range(0, H + step, step):
            for gx in range(0, W + step, step):
                rr = step * 0.42 * (0.25 + 0.75 * (gx / W))
                d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], fill=_mix(pal.accent, pal.primary, 0.3 + 0.7 * (gy / H)))
    elif kind == "rings":
        d.rectangle([0, 0, W, H], fill=pal.deep)
        cx, cy = W * (0.3 + 0.4 * r.random()), H * (0.35 + 0.3 * r.random())
        for i in range(12, 0, -1):
            rad = i * max(W, H) / 11
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=_mix(pal.accent, pal.primary, i / 12), width=max(3, W // 70))
    elif kind == "sunburst":
        d.rectangle([0, 0, W, H], fill=pal.primary)
        cx, cy = W / 2, H * 0.85
        n = 18
        for i in range(n):
            a0, a1 = math.pi + i * math.pi / n, math.pi + (i + 0.5) * math.pi / n
            d.polygon([(cx, cy), (cx + math.cos(a0) * W, cy + math.sin(a0) * W), (cx + math.cos(a1) * W, cy + math.sin(a1) * W)], fill=_mix(pal.accent, pal.primary, 0.55))
        d.ellipse([cx - W * 0.16, cy - W * 0.16, cx + W * 0.16, cy + W * 0.16], fill=pal.accent)
    elif kind == "skyline":
        for y in range(H):
            d.line([(0, y), (W, y)], fill=_mix(pal.acc2, pal.primary, y / H))
        d.ellipse([W * 0.68, H * 0.12, W * 0.68 + H * 0.2, H * 0.12 + H * 0.2], fill=pal.accent)
        x = -10
        while x < W:
            bw = r.randint(W // 16, W // 8)
            bh = r.randint(int(H * 0.2), int(H * 0.62))
            d.rectangle([x, H - bh, x + bw, H], fill=_mix(pal.deep, pal.primary, 0.75 if r.random() < 0.5 else 0.55))
            for wy in range(H - bh + 12, H - 8, 22):
                for wx in range(x + 8, x + bw - 8, 18):
                    if r.random() < 0.45:
                        d.rectangle([wx, wy, wx + 7, wy + 9], fill=pal.accent)
            x += bw + r.randint(2, 10)
    elif kind == "mosaic":
        cols = [pal.primary, pal.accent, pal.light, pal.deep, pal.acc2]
        s = max(40, W // 8)
        for gy in range(0, H, s):
            for gx in range(0, W, s):
                d.rectangle([gx, gy, gx + s, gy + s], fill=r.choice(cols))
                if r.random() < 0.5:
                    d.pieslice([gx, gy, gx + 2 * s, gy + 2 * s], 180, 270, fill=r.choice(cols))
    elif kind == "petals":
        d.rectangle([0, 0, W, H], fill=pal.pale)
        cx, cy = W / 2, H / 2
        for i in range(9):
            a = i / 9 * 2 * math.pi + r.random() * 0.1
            pr = min(W, H) * 0.34
            px, py = cx + math.cos(a) * pr * 0.55, cy + math.sin(a) * pr * 0.55
            d.ellipse([px - pr * 0.42, py - pr * 0.42, px + pr * 0.42, py + pr * 0.42], fill=_mix(pal.accent if i % 2 else pal.primary, "#ffffff", 0.6 + 0.04 * (i % 3)))
        d.ellipse([cx - pr * 0.2, cy - pr * 0.2, cx + pr * 0.2, cy + pr * 0.2], fill=pal.accent)
    elif kind == "network":
        d.rectangle([0, 0, W, H], fill=pal.deep)
        nodes = [(r.randint(0, W), r.randint(0, H)) for _ in range(26)]
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                if (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 < (W * 0.28) ** 2:
                    d.line([a, b], fill=_mix(pal.accent, pal.deep, 0.5), width=2)
        for a in nodes:
            rr = r.randint(5, 13)
            d.ellipse([a[0] - rr, a[1] - rr, a[0] + rr, a[1] + rr], fill=pal.accent if r.random() < 0.5 else pal.light)
    elif kind == "stripes":
        s = max(22, W // 18)
        for i, x in enumerate(range(-H, W, s)):
            d.polygon([(x, H), (x + s // 2, H), (x + s // 2 + H, 0), (x + H, 0)], fill=pal.accent if i % 3 == 0 else (pal.primary if i % 3 == 1 else pal.light))
    else:
        d.rectangle([0, 0, W, H], fill=pal.primary)
    return base.resize((w, h), Image.LANCZOS)


def _cover(img, w, h):
    img = img.convert("RGB")
    s = max(w / img.width, h / img.height)
    img = img.resize((max(w, int(img.width * s) + 1), max(h, int(img.height * s) + 1)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def compose(kind=None, shape="rounded", w=240, h=240, pal=None, seed=1, file=None):
    """RGBA image of the given size: art (or the supplied photo) cut into `shape`. tv and dither add a frame."""
    pal = pal or Pal("#1e3a8a", "#f59e0b")
    if file and os.path.exists(file):
        src = _cover(Image.open(file), w, h)
    else:
        src = art_surface(kind if kind in ART_KINDS else "gradient", w, h, pal, seed)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shape == "tv":
        pad = max(10, w // 14)
        screen = shape_mask("rounded", w - 2 * pad, h - 2 * pad - 10, seed)
        bez = Image.new("RGB", (w, h), _mix(pal.pale, "#ffffff", 0.7))
        base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        base.paste(Image.new("RGB", (w, h), _mix(pal.light, pal.primary, 0.6)), (0, 0), shape_mask("tv", w, h, seed))
        inner = src.resize((w - 2 * pad, h - 2 * pad - 10))
        base.paste(inner, (pad, pad), screen)
        d = ImageDraw.Draw(base)
        for i in range(4):
            d.ellipse([w - pad - 12 * (i + 1) - 6, h - pad + 1, w - pad - 12 * (i + 1) + 3, h - pad + 10], fill=pal.deep)
        return base
    if shape == "dither":
        m = shape_mask("dither", w, h, seed)
        band = max(10, w // 18)
        inner = shape_mask("rounded", w - 2 * band, h - 2 * band, seed)
        frame = Image.new("RGB", (w, h), pal.accent)
        d = ImageDraw.Draw(frame)
        px = max(4, band // 3)
        for y in range(0, h, px):
            for x in range(0, w, px):
                if ((x // px) + (y // px)) % 2 == 0 or (x * 7 + y * 13) % 5 == 0:
                    d.rectangle([x, y, x + px - 1, y + px - 1], fill=_mix(pal.accent, pal.light, 0.55))
        out.paste(frame, (0, 0), m)
        out.paste(src.resize((w - 2 * band, h - 2 * band)), (band, band), inner)
        return out
    out.paste(src, (0, 0), shape_mask(shape, w, h, seed))
    return out


def monogram(text, size, pal, seed=1):
    """Initials on a coloured circle. Used when a person has no supplied photo; it does not pretend to be a photograph."""
    ini = "".join(p[0] for p in text.replace("-", " ").split()[:2]).upper() or "?"
    im = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cols = [pal.primary, pal.accent, pal.light, pal.deep]
    bg = cols[seed % 4]
    d.ellipse([0, 0, size * SS - 1, size * SS - 1], fill=bg)
    f = font(int(size * SS * 0.38))
    tw = d.textlength(ini, font=f)
    lum = (0.299 * _rgb(bg)[0] + 0.587 * _rgb(bg)[1] + 0.114 * _rgb(bg)[2]) if isinstance(bg, str) else (0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2])
    d.text(((size * SS - tw) / 2, size * SS * 0.3), ini, font=f, fill="#ffffff" if lum < 150 else "#111827")
    return im.resize((size, size), Image.LANCZOS)


def wordmark(text, w, h, pal, on_dark=False):
    """A text wordmark in a circle badge (used when no logo file is supplied)."""
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, w * SS - 1, h * SS - 1], fill="#ffffff", outline=pal.light, width=3 * SS)
    size = int(h * SS * 0.2)
    f = font(size)
    while d.textlength(text, font=f) > w * SS * 0.74 and size > 12:
        size -= 4
        f = font(size)
    tw = d.textlength(text, font=f)
    d.text(((w * SS - tw) / 2, h * SS * 0.5 - size * 0.55), text, font=f, fill=pal.deep if isinstance(pal.deep, str) else "#111827")
    return im.resize((w, h), Image.LANCZOS)


def badge(text, size, pal):
    """Starburst sticker with short text, e.g. a fact such as '1,000+ sessions'."""
    S = size * SS
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n = 18
    pts = []
    for i in range(n * 2):
        a = i / (n * 2) * 2 * math.pi
        rr = S / 2 * (1.0 if i % 2 == 0 else 0.88)
        pts.append((S / 2 + math.cos(a) * rr, S / 2 + math.sin(a) * rr))
    fill = pal.accent
    d.polygon(pts, fill=fill)
    words = text.split()
    lines, cur = [], ""
    f = font(int(S * 0.15))
    for wd in words:
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=f) < S * 0.66:
            cur = t
        else:
            lines.append(cur); cur = wd
    lines.append(cur)
    lines = lines[:3]
    lum = 0.299 * _rgb(fill)[0] + 0.587 * _rgb(fill)[1] + 0.114 * _rgb(fill)[2]
    col = "#ffffff" if lum < 150 else "#111827"
    lh = int(S * 0.17)
    y = S / 2 - lh * len(lines) / 2
    for ln in lines:
        d.text(((S - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=col)
        y += lh
    return im.resize((size, size), Image.LANCZOS)


def edge_strip(kind, w, h, top, bottom):
    """A full-width strip: `top` colour above, `bottom` colour below, separated by a curve. top = the section above, bottom = the section below."""
    W, H = w * SS, h * SS
    im = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(im)
    pts = []
    for x in range(0, W + 1, 4):
        t = x / W
        if kind == "curve":      # section above bulges downward in the middle
            y = H * 0.02 + H * 0.96 * math.sin(math.pi * t) ** 0.7
        elif kind == "dip":      # section below rises in the middle
            y = H * 0.98 - H * 0.96 * math.sin(math.pi * t) ** 0.7
        elif kind == "wave":
            y = H * 0.5 + math.sin(t * 2 * math.pi * 2) * H * 0.38
        elif kind == "slant":
            y = H * 0.98 - H * 0.96 * t
        else:
            y = H
        pts.append((x, y))
    d.polygon(pts + [(W, H), (0, H)], fill=bottom)
    return im.resize((w, h), Image.LANCZOS)


def png(img):
    b = io.BytesIO()
    if img.mode == "RGBA":
        img.save(b, "PNG", optimize=True)
    else:
        img.convert("RGB").save(b, "PNG", optimize=True)
    return b.getvalue()


def name_for(data):
    return hashlib.sha1(data).hexdigest()[:12] + ".png"
