"""Art engine 8: adds slices (angled ribbon panels), shapes (stacked flat geometry on saturated field), collage (flat rectangles + outlined circle), glyph (monospace matrix texture), tiles8 (portrait/UI mosaic)."""
import math, random
from PIL import Image, ImageDraw, ImageFont
import art6, art7
from art7 import _rgb, _finish, _mix

NEW8 = ["slices", "shapes", "collage", "glyph", "tiles8"]
_prev = art6.art_surface


def _font(sz):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]:
        try: return ImageFont.truetype(p, sz)
        except Exception: pass
    return ImageFont.load_default()


def art_surface8(kind, w, h, pal, seed=1):
    if kind not in NEW8:
        return _prev(kind, w, h, pal, seed)
    r = random.Random(seed * 7 + 3)
    W, H = w * 2, h * 2
    base = Image.new("RGB", (W, H), pal.deep)
    if kind == "slices":
        src = art7.art_surface7("ribbons", w * 2, h * 2, pal, seed + 5).convert("RGB")
        base = Image.new("RGB", (W, H), _rgb(pal.deep))
        n = 4; sw = W // n; skew = int(H * 0.22)
        for i in range(n):
            x0 = i * sw
            strip = src.crop((x0, 0, x0 + sw, H))
            off = int(H * (0.14 * i + 0.05 * r.random()))
            strip = Image.fromarray(__import__("numpy").roll(__import__("numpy").asarray(strip), off, axis=0))
            m = Image.new("L", (sw, H), 0); ImageDraw.Draw(m).polygon([(0, skew), (sw - 6, 0), (sw - 6, H - skew), (0, H)], fill=255)
            base.paste(strip, (x0, 0), m)
    elif kind == "shapes":
        for y in range(H): base.paste(_mix(pal.primary, pal.deep, 0.25 + 0.2 * y / H), (0, y, W, y + 1))
        d = ImageDraw.Draw(base)
        cx, cy = W * 0.5, H * 0.98; R = H * 0.78
        d.pieslice([cx - R, cy - R, cx + R, cy + R], 180, 360, fill=_rgb(pal.light))
        d.rectangle([cx - R * 0.62, cy - R * 0.62, cx + R * 0.62, cy], fill=_rgb(pal.deep))
        d.pieslice([cx - R * 0.5, cy - R * 0.5, cx + R * 0.5, cy + R * 0.5], 180, 360, fill=_rgb(pal.pale))
        d.rectangle([cx - R * 0.34, cy - R * 0.34, cx + R * 0.34, cy], fill=_rgb(pal.accent))
        d.polygon([(cx - R * 0.22, cy), (cx, cy - R * 0.3), (cx + R * 0.22, cy)], fill=_rgb(pal.primary))
        d.ellipse([cx - R * 0.1, cy - R * 0.14, cx + R * 0.1, cy + R * 0.06], fill=_rgb(pal.light))
    elif kind == "collage":
        base = Image.new("RGB", (W, H), (250, 250, 247)); d = ImageDraw.Draw(base)
        cols = [_rgb(pal.accent), _rgb(pal.primary), _rgb(pal.deep), _rgb(pal.light)]
        d.rectangle([W * 0.08, H * 0.1, W * 0.2, H * 0.28], fill=cols[2])
        d.rectangle([W * 0.1, H * 0.62, W * 0.4, H * 0.76], fill=cols[0])
        d.rectangle([W * 0.2, H * 0.22, W * 0.62, H * 0.9], fill=cols[3])
        d.rectangle([W * 0.7, H * 0.1, W * 0.94, H * 0.6], fill=cols[1])
        d.ellipse([W * 0.46, H * 0.12, W * 0.86, H * 0.12 + W * 0.4], outline=_rgb(pal.deep), width=max(3, W // 220))
        d.line([(W * 0.57, H * 0.4), (W * 0.64, H * 0.52), (W * 0.78, H * 0.3)], fill=_rgb(pal.deep), width=max(4, W // 160))
    elif kind == "glyph":
        base = Image.new("RGB", (W, H), _rgb(pal.accent)); d = ImageDraw.Draw(base)
        f = _font(max(12, W // 60)); chars = "01{}[]<>/=+*#:;"; cw = max(10, W // 45); ch = max(14, W // 38)
        tint = _mix(pal.accent, "#ffffff", 0.28)
        for gy in range(0, H, ch):
            for gx in range(0, W, cw):
                if r.random() < 0.55: d.text((gx, gy), r.choice(chars), font=f, fill=tint)
    elif kind == "tiles8":
        base = Image.new("RGB", (W, H), _rgb(pal.deep)); d = ImageDraw.Draw(base)
        g = max(8, W // 70); cols, rows = 5, 3; tw = (W - g * (cols + 1)) // cols; th = (H - g * (rows + 1)) // rows
        fills = [pal.light, pal.pale, pal.accent, pal.primary, (250, 250, 252)]
        for ry in range(rows):
            for cx_ in range(cols):
                x0, y0 = g + cx_ * (tw + g), g + ry * (th + g)
                f = _rgb(fills[(ry * 2 + cx_ * 3 + seed) % len(fills)])
                d.rounded_rectangle([x0, y0, x0 + tw, y0 + th], radius=g, fill=f)
                if (ry + cx_) % 2 == 0:
                    d.ellipse([x0 + tw * 0.3, y0 + th * 0.12, x0 + tw * 0.7, y0 + th * 0.12 + tw * 0.4], fill=(60, 60, 70, 255))
                    d.rounded_rectangle([x0 + tw * 0.15, y0 + th * 0.6, x0 + tw * 0.85, y0 + th * 0.9], radius=g, fill=(60, 60, 70, 255))
                else:
                    for k in range(3): d.rounded_rectangle([x0 + tw * 0.12, y0 + th * (0.18 + 0.25 * k), x0 + tw * (0.5 + 0.35 * r.random()), y0 + th * (0.28 + 0.25 * k)], radius=4, fill=(40, 40, 60, 255))
    return _finish(base, seed).resize((w, h), Image.LANCZOS)


art6.ART_KINDS = list(art6.ART_KINDS) + [k for k in NEW8 if k not in art6.ART_KINDS]
art6.art_surface = art_surface8
