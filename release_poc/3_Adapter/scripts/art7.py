"""Art engine 7: richer procedural art (soft meshes, risograph overprint, contour fields, bauhaus blocks, glass layers, aurora, ribbons, orbit) plus a finishing pass
(film grain and gentle vignette) applied to all procedural art. Deterministic from (kind, size, palette, seed). Pillow + numpy only."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import art6
from art6 import _mix

def _rgb(c):
    return tuple(c) if not isinstance(c,str) else art6._rgb(c)

NEW_KINDS = ["mesh", "riso", "contour", "bauhaus", "glass", "aurora", "ribbons", "orbit", "interface", "pixels", "scene"]
_old = art6.art_surface


def _blur(im, r): return im.filter(ImageFilter.GaussianBlur(r))


def _grain(im, seed, amt=7):
    rng = np.random.RandomState(seed + 91)
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    n = rng.normal(0, amt, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8))


def _vignette(im, strength=0.22):
    W, H = im.size
    y, x = np.ogrid[:H, :W]
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    f = 1 - strength * np.clip(d - 0.55, 0, 1) ** 1.5
    a = np.asarray(im.convert("RGB")).astype(np.float32) * f[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _finish(im, seed):
    return _grain(_vignette(im), seed)


def _layer(W, H):
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def _over(base, layer):
    return Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")


def art_surface7(kind, w, h, pal, seed=1):
    if kind not in NEW_KINDS:
        return _finish(_old(kind, w, h, pal, seed), seed).resize((w, h)) if kind in art6.ART_KINDS_BASE else _old(kind, w, h, pal, seed)
    r = random.Random(seed)
    W, H = w * 2, h * 2
    S = max(W, H)
    base = Image.new("RGB", (W, H), pal.deep)
    if kind == "mesh":
        cols = [pal.primary, pal.light, pal.accent, pal.deep, pal.primary, pal.acc2, pal.deep]
        lay = _layer(W, H); d = ImageDraw.Draw(lay)
        for i in range(7):
            cx, cy, rr = r.random() * W, r.random() * H, S * ((0.2 if cols[i % len(cols)] in (pal.accent, pal.acc2) else 0.28) + 0.12 * r.random())
            c = _rgb(cols[i % len(cols)])
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=c + (255,))
        base = _over(base, _blur(lay, S * 0.07))
    elif kind == "aurora":
        lay = _layer(W, H); d = ImageDraw.Draw(lay)
        for i in range(5):
            y0 = H * (0.15 + 0.17 * i); ph = r.random() * 6; amp = H * 0.09
            top = [(x, y0 + math.sin(x / W * 4 + ph) * amp) for x in range(0, W + 10, 10)]
            bot = [(x, y0 + H * 0.16 + math.sin(x / W * 3 + ph + 1) * amp) for x in range(W, -1, -10)]
            c = _rgb(pal.accent) if i % 2 == 0 else _rgb(pal.light)
            d.polygon(top + bot, fill=c + (150 - i * 14,))
        base = _over(base, _blur(lay, S * 0.045))
        d2 = ImageDraw.Draw(base)
        for _ in range(40):
            x, y, rr = r.random() * W, r.random() * H * 0.6, r.random() * 3 + 1
            d2.ellipse([x - rr, y - rr, x + rr, y + rr], fill=_mix("#ffffff", pal.deep, 0.5 + 0.4 * r.random()))
    elif kind == "riso":
        base = Image.new("RGB", (W, H), _mix(pal.pale, "#ffffff", 0.5))
        lay = _layer(W, H)
        for i, col in enumerate([pal.primary, pal.accent, pal.light]):
            l = _layer(W, H); d = ImageDraw.Draw(l)
            for _ in range(3):
                cx, cy, rr = r.random() * W, r.random() * H, S * (0.14 + 0.2 * r.random())
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=_rgb(col) + (170,))
            lay = Image.alpha_composite(lay, l)
        base = _over(base, lay)
        d = ImageDraw.Draw(base); step = max(14, W // 34)
        for gy in range(0, H, step):
            for gx in range(0, W, step):
                rr = step * 0.18 * (gx / W)
                d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], fill=pal.deep)
    elif kind == "contour":
        yy, xx = np.mgrid[:H, :W].astype(np.float32)
        ph = [r.random() * 6 for _ in range(4)]
        f = (np.sin(xx / W * 5 + ph[0]) + np.sin(yy / H * 6 + ph[1]) + np.sin((xx + yy) / S * 7 + ph[2]) + np.sin(np.hypot(xx - W * .6, yy - H * .4) / S * 9 + ph[3])) / 4
        lv = (f * 9) % 1
        line = (np.abs(lv - 0.5) < 0.05).astype(np.float32)
        t = (f + 1) / 2
        c1, c2, c3 = np.array(_rgb(pal.deep)), np.array(_rgb(pal.primary)), np.array(_rgb(pal.accent))
        col = (c1 * (1 - t[..., None]) + c2 * t[..., None])
        col = col * (1 - line[..., None]) + c3 * line[..., None]
        base = Image.fromarray(col.astype(np.uint8))
    elif kind == "bauhaus":
        base = Image.new("RGB", (W, H), _mix(pal.pale, "#ffffff", 0.35)); d = ImageDraw.Draw(base)
        cs = [pal.primary, pal.accent, pal.deep, pal.light]
        g = max(W, H) // 4
        for gy in range(0, H, g):
            for gx in range(0, W, g):
                c = r.choice(cs); k = r.randint(0, 4)
                if k == 0: d.ellipse([gx + 8, gy + 8, gx + g - 8, gy + g - 8], fill=c)
                elif k == 1: d.pieslice([gx - g, gy - g, gx + g, gy + g], 0, 90, fill=c)
                elif k == 2: d.rectangle([gx, gy + g // 2, gx + g, gy + g], fill=c)
                elif k == 3: d.polygon([(gx, gy + g), (gx + g, gy + g), (gx + g, gy)], fill=c)
                else: d.pieslice([gx, gy, gx + 2 * g, gy + 2 * g], 180, 270, fill=c)
    elif kind == "glass":
        for y in range(H):
            base.paste(_mix(pal.primary, pal.deep, y / H), (0, y, W, y + 1))
        lay = _layer(W, H); d = ImageDraw.Draw(lay)
        for i in range(4):
            x0, y0 = W * (0.05 + 0.2 * i) + r.random() * 30, H * (0.1 + 0.12 * i)
            ww, hh = W * 0.5, H * 0.6
            d.rounded_rectangle([x0, y0, x0 + ww, y0 + hh], radius=S // 14, fill=(_rgb(pal.accent if i == 2 else pal.light)) + (60 if i != 2 else 150,), outline=(255, 255, 255, 140), width=3)
        base = _over(base, lay)
    elif kind == "ribbons":
        for y in range(H):
            base.paste(_mix(pal.primary, pal.deep, 0.3 + 0.7 * y / H), (0, y, W, y + 1))
        d = ImageDraw.Draw(base)
        for i in range(9):
            ph = r.random() * 6; amp = H * (0.12 + 0.05 * r.random()); y0 = H * (0.1 + 0.1 * i); th = H * 0.05
            top = [(x, y0 + math.sin(x / W * 3.2 + ph) * amp) for x in range(0, W + 12, 12)]
            bot = [(x, y0 + th + math.sin(x / W * 3.2 + ph + 0.25) * amp) for x in range(W + 12, -1, -12)]
            d.polygon(top + bot, fill=_mix(pal.accent, pal.light, i / 8) if i % 2 == 0 else _mix(pal.light, pal.primary, 0.5))
    elif kind == "orbit":
        d = ImageDraw.Draw(base); cx, cy = W * (0.55 + 0.15 * r.random()), H * 0.5
        for i in range(1, 9):
            rr = S * 0.09 * i
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=_mix(pal.accent, pal.deep, 0.15 + 0.1 * i), width=max(2, W // 260))
            a = r.random() * 6.28
            px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr; pr = S * 0.012 * (1 + (i % 3))
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=pal.accent if i % 2 else pal.light)
        pr = S * 0.1
        d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=pal.accent)
        d.ellipse([cx - pr * 0.6, cy - pr * 0.9, cx + pr * 0.9, cy + pr * 0.4], fill=_mix(pal.accent, "#ffffff", 0.5))
    elif kind == "interface":
        for y in range(H):
            base.paste(_mix(pal.primary, pal.deep, 0.35 + 0.65 * y / H), (0, y, W, y + 1))
        d = ImageDraw.Draw(base, "RGBA")
        wx0, wy0, wx1, wy1 = W * 0.08, H * 0.14, W * 0.92, H * 0.96
        d.rounded_rectangle([wx0 + 10, wy0 + 14, wx1 + 10, wy1 + 14], radius=S // 40, fill=(0, 0, 0, 70))
        d.rounded_rectangle([wx0, wy0, wx1, wy1], radius=S // 40, fill=(250, 251, 253, 255))
        d.rectangle([wx0, wy0 + H * 0.07, wx1, wy0 + H * 0.072], fill=(225, 229, 236, 255))
        for i, c in enumerate([(240, 110, 100), (245, 190, 80), (110, 205, 120)]):
            d.ellipse([wx0 + W * 0.025 + i * W * 0.035, wy0 + H * 0.022, wx0 + W * 0.025 + i * W * 0.035 + W * 0.02, wy0 + H * 0.022 + W * 0.02], fill=c + (255,))
        sx = wx0 + W * 0.22
        d.rectangle([wx0, wy0 + H * 0.072, sx, wy1], fill=(241, 243, 247, 255))
        for i in range(5):
            yy = wy0 + H * (0.12 + 0.1 * i)
            d.rounded_rectangle([wx0 + W * 0.02, yy, sx - W * 0.02, yy + H * 0.05], radius=6, fill=_rgb(pal.accent) + (255,) if i == 1 else (226, 230, 238, 255))
        cx0 = sx + W * 0.03; bw = (wx1 - cx0 - W * 0.03)
        d.rounded_rectangle([cx0, wy0 + H * 0.12, cx0 + bw * 0.46, wy0 + H * 0.3], radius=8, fill=_rgb(pal.pale) + (255,))
        d.rounded_rectangle([cx0 + bw * 0.52, wy0 + H * 0.12, cx0 + bw, wy0 + H * 0.3], radius=8, fill=(236, 239, 245, 255))
        bx = cx0; by1 = wy1 - H * 0.05
        for i in range(9):
            hh = H * (0.08 + 0.3 * r.random()); x0 = bx + i * bw / 9
            d.rounded_rectangle([x0 + 4, by1 - hh, x0 + bw / 9 - 8, by1], radius=4, fill=(_rgb(pal.primary) if i % 3 else _rgb(pal.accent)) + (255,))
        pts = [(cx0 + bw * k / 8, wy0 + H * 0.44 + math.sin(k * 0.9 + r.random()) * H * 0.05) for k in range(9)]
        d.line(pts, fill=_rgb(pal.accent) + (255,), width=max(3, W // 200))
    elif kind == "pixels":
        d = ImageDraw.Draw(base); g = max(14, W // 28)
        cols = [pal.deep, pal.primary, pal.light, pal.accent]
        for gy in range(0, H, g):
            for gx in range(0, W, g):
                t = (gx / W) * 0.7 + (gy / H) * 0.3 + (r.random() - 0.5) * 0.5
                c = cols[0] if t < 0.25 else cols[1] if t < 0.5 else cols[2] if t < 0.75 else cols[3]
                if r.random() < 0.9: d.rectangle([gx, gy, gx + g - 2, gy + g - 2], fill=c)
    elif kind == "scene":
        for y in range(H):
            base.paste(_mix(pal.light, pal.pale, y / H), (0, y, W, y + 1))
        d = ImageDraw.Draw(base, "RGBA")
        sx, sy, sr = W * (0.15 + 0.7 * r.random()), H * 0.22, H * 0.11
        d.ellipse([sx - sr * 1.8, sy - sr * 1.8, sx + sr * 1.8, sy + sr * 1.8], fill=_rgb(pal.accent) + (50,))
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=_rgb(pal.accent) + (255,))
        for i in range(4):
            cx, cy = W * r.random(), H * (0.1 + 0.25 * r.random()); cw = W * (0.1 + 0.08 * r.random())
            for k in range(3):
                d.ellipse([cx + k * cw * 0.35, cy - cw * 0.12, cx + k * cw * 0.35 + cw * 0.5, cy + cw * 0.14], fill=(255, 255, 255, 215))
        for b in range(2):
            bx, by, br = W * (0.2 + 0.5 * r.random()), H * (0.18 + 0.2 * r.random()), H * 0.08
            col = _rgb(pal.accent if b else pal.primary)
            d.ellipse([bx - br, by - br * 1.2, bx + br, by + br * 1.2], fill=col + (255,))
            d.polygon([(bx - br * 0.5, by + br * 1.0), (bx + br * 0.5, by + br * 1.0), (bx + br * 0.2, by + br * 1.7), (bx - br * 0.2, by + br * 1.7)], fill=_rgb(pal.deep) + (255,))
        layers = [(0.58, pal.light), (0.68, pal.primary), (0.8, pal.deep)]
        for li, (yy, c) in enumerate(layers):
            pts = [(0, H)]
            for k in range(0, 21):
                x = W * k / 20
                pts.append((x, H * yy + math.sin(k * 0.7 + li * 2 + r.random() * 0.4) * H * 0.05))
            pts.append((W, H)); d.polygon(pts, fill=_rgb(c) + (255,))
            for t in range(6 + li * 3):
                tx = W * r.random(); ty = H * yy + math.sin((tx / W) * 14 + li * 2) * H * 0.05
                th = H * (0.07 + 0.05 * r.random())
                d.polygon([(tx - th * 0.35, ty + th * 0.4), (tx + th * 0.35, ty + th * 0.4), (tx, ty - th)], fill=_rgb(pal.deep if li < 2 else pal.primary) + (255,))
        vx, vy = W * (0.3 + 0.4 * r.random()), H * 0.88; vw = W * 0.1
        d.rounded_rectangle([vx, vy - vw * 0.5, vx + vw, vy], radius=8, fill=_rgb(pal.accent) + (255,))
        d.rectangle([vx + vw * 0.15, vy - vw * 0.42, vx + vw * 0.85, vy - vw * 0.22], fill=(255, 255, 255, 230))
        for wx in (0.22, 0.78):
            d.ellipse([vx + vw * wx - 7, vy - 7, vx + vw * wx + 7, vy + 7], fill=(30, 30, 40, 255))
    return _finish(base, seed).resize((w, h), Image.LANCZOS)


art6.ART_KINDS_BASE = list(art6.ART_KINDS)
art6.ART_KINDS = art6.ART_KINDS_BASE + NEW_KINDS
_prev_surface = art6.art_surface
art6.art_surface = art_surface7
