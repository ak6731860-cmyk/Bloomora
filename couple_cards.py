"""Couple cards: two names, a boy and a girl, and a love-filled theme.

Five different cards, each with its own scene, pose and palette. The people
are drawn as elegant silhouettes with Pillow (no image files needed).
"""

import io
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import cards
import silhouette
from figures import heart, heart_points, spline
from cards import (
    CARD_SIZE,
    _bokeh,
    _chrome,
    _corners,
    _divider,
    _flare,
    _font,
    _glass_panel,
    _gradient_text,
    _name_font,
    _radial,
    _star,
    _vignette,
    clean_card_name,
)

SS = 2  # the illustration is drawn at 2x and shrunk for smooth edges

CLASSIC_STYLES = {
    "royal": {
        "label": "👑 Royal Romance", "bg": ((92, 12, 34), (20, 3, 10)),
        "text": ((255, 238, 200), (240, 196, 120), (176, 120, 50)),
        "line": (226, 180, 100), "dim": (206, 160, 112), "glow": (255, 190, 120),
        "tag": "T W O   H E A R T S ,   O N E   C R O W N",
        "cameo": "taj", "story": "SHAH JAHAN  &  MUMTAZ", 
    },
    "moon": {
        "label": "🌙 Moonlit Love", "bg": ((28, 34, 92), (5, 7, 24)),
        "text": ((255, 255, 255), (214, 224, 250), (150, 166, 214)),
        "line": (196, 208, 240), "dim": (150, 164, 206), "glow": (180, 200, 255),
        "tag": "U N D E R   T H E   S A M E   M O O N",
        "cameo": "desert", "story": "LAILA  &  MAJNU", 
    },
    "garden": {
        "label": "🌹 Rose Garden", "bg": ((255, 240, 238), (244, 210, 214)),
        "text": ((236, 150, 150), (190, 84, 108), (128, 44, 70)),
        "line": (190, 84, 108), "dim": (180, 108, 124), "glow": (255, 214, 214),
        "tag": "L O V E   I N   B L O O M",
        "cameo": "balcony", "story": "ROMEO  &  JULIET", 
    },
    "wedding": {
        "label": "💍 Royal Wedding", "bg": ((120, 8, 24), (28, 2, 8)),
        "text": ((255, 244, 214), (246, 206, 120), (190, 130, 40)),
        "line": (246, 200, 110), "dim": (236, 190, 120), "glow": (255, 176, 80),
        "tag": "S H U B H   V I V A H",
        "cameo": None, "story": None, 
    },
}


# ----------------------------------------------------------------------------
# Small shapes
# ----------------------------------------------------------------------------


def heart_points(cx, cy, size, steps=48):
    pts = []
    for k in range(steps):
        t = math.tau * k / steps
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * size / 17, cy - y * size / 17))
    return pts


def heart(draw, cx, cy, size, fill=None, outline=None, width=2):
    draw.polygon(heart_points(cx, cy, size), fill=fill, outline=outline, width=width) if width else draw.polygon(heart_points(cx, cy, size), fill=fill)


def _ellipse(d, cx, cy, rx, ry, fill):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill)


def _limb(d, points, width, fill):
    """A thick, round-ended line through several points."""
    for a, b in zip(points, points[1:]):
        d.line([a, b], fill=fill, width=int(width))
    for p in points:
        r = width / 2
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)


# ----------------------------------------------------------------------------
# Scenes: backdrop + the silhouette pose (silhouette.py)
# ----------------------------------------------------------------------------

W2, H2 = CARD_SIZE[0] * SS, 640 * SS  # illustration layer (placed at y = 222 on the card)


def _glow(layer, cx, cy, rx, ry, color, alpha=150):
    g = Image.new("L", layer.size, 0)
    ImageDraw.Draw(g).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=alpha)
    g = g.filter(ImageFilter.GaussianBlur(min(rx, ry) * 0.45))
    layer.paste(Image.new("RGBA", layer.size, color + (255,)), (0, 0), g)


def _petals(d, rng, color, count, area, size=(14, 30)):
    x0, y0, x1, y1 = area
    for _ in range(count):
        x, y = rng.randint(x0, x1), rng.randint(y0, y1)
        r = rng.randint(*size)
        a = rng.random() * math.tau
        cards._leaf(d, x, y, a, color, r * 2, r, 0.9)


def spline_open(points, per=10):
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for k in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[k - 1], pts[k], pts[k + 1], pts[k + 2]
        for s in range(per):
            t = s / per
            out.append(tuple(0.5 * ((2 * p1[a]) + (-p0[a] + p2[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t + (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    out.append(points[-1])
    return out


def _couple(layer, spec, pose, glow, **kw):
    shadow = Image.new("L", layer.size, 0)
    ImageDraw.Draw(shadow).ellipse([W2 // 2 - 520, silhouette.BASE - 16, W2 // 2 + 560, silhouette.BASE + 46], fill=150)
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    layer.paste(Image.new("RGBA", layer.size, (0, 0, 0, 255)), (0, 0), shadow)
    layer.alpha_composite(silhouette.POSES[pose](layer.size, glow, W2 // 2 - 10, **kw))


def scene_royal(layer, spec, rng):
    cx = W2 // 2
    _glow(layer, cx, H2 * 0.5, 700, 520, spec["glow"], 120)
    d = ImageDraw.Draw(layer)
    heart(d, cx + 40, H2 * 0.46, 560, outline=spec["line"] + (170,), width=5)
    heart(d, cx + 40, H2 * 0.46, 640, outline=spec["line"] + (80,), width=2)
    cards._crown(d, cx + 40, int(H2 * 0.46 - 560 * 0.62), spec["line"])
    d = ImageDraw.Draw(layer)
    _petals(d, rng, (255, 120, 140), 24, (100, 100, W2 - 100, H2 - 100))
    _couple(layer, spec, "embrace", (255, 214, 150))


def scene_moon(layer, spec, rng):
    d = ImageDraw.Draw(layer)
    cx = W2 // 2
    mx, my, r = cx + 120, int(H2 * 0.5), 520
    _glow(layer, mx, my, r * 1.3, r * 1.2, spec["glow"], 80)
    d = ImageDraw.Draw(layer)
    d.ellipse([mx - r, my - r, mx + r, my + r], fill=(250, 244, 220, 255))
    d.ellipse([mx - r + 170, my - r - 40, mx + r + 170, my + r - 40], fill=(0, 0, 0, 0))
    for _ in range(30):
        x, y = rng.randint(80, W2 - 80), rng.randint(60, H2 - 260)
        _star(d, x, y, rng.choice([8, 12, 18, 26]), (255, 255, 255, rng.randint(120, 230)))
    _couple(layer, spec, "backhug", (200, 216, 255))


def scene_garden(layer, spec, rng):
    d = ImageDraw.Draw(layer)
    cx = W2 // 2
    pts = heart_points(cx + 40, H2 * 0.45, 620, 90)
    palette = [(214, 92, 118), (240, 140, 150), (255, 190, 196), (178, 52, 84)]
    for i, (x, y) in enumerate(pts):
        r = rng.randint(28, 46)
        col = palette[i % 4]
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (235,))
        d.ellipse([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55], outline=(255, 235, 235, 190), width=3)
        cards._leaf(d, x + r, y - r * 0.4, rng.random() * math.tau, (96, 140, 96), 46, 18, 1.0)
    _petals(d, rng, (232, 120, 140), 22, (100, 100, W2 - 100, H2 - 120))
    _couple(layer, spec, "dip", (255, 236, 226))


def _marigold_string(d, rng, x0, x1, y0, sag, count):
    for t in range(count):
        u = t / (count - 1)
        x = x0 + (x1 - x0) * u
        y = y0 + math.sin(u * math.pi) * sag
        r = rng.randint(16, 22)
        col = [(255, 150, 30), (255, 190, 50), (250, 110, 40)][t % 3]
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,), outline=(150, 70, 10, 255), width=3)


def scene_wedding(layer, spec, rng):
    cx = W2 // 2
    _glow(layer, cx, H2 * 0.5, 760, 540, spec["glow"], 130)
    d = ImageDraw.Draw(layer)
    # mandap: pointed arch of gold with marigold garlands hanging from it
    line = spec["line"] + (230,)
    arch = [(cx - 780, H2), (cx - 780, H2 * 0.42), (cx - 640, H2 * 0.22), (cx - 380, H2 * 0.08), (cx, -10), (cx + 380, H2 * 0.08), (cx + 640, H2 * 0.22), (cx + 780, H2 * 0.42), (cx + 780, H2)]
    pts = spline_open(arch)
    d.line(pts, fill=line, width=10, joint="curve")
    d.line([(x, y + 26) for x, y in pts], fill=spec["line"] + (110,), width=3)
    for k in range(8):  # hanging marigold strands
        x = cx - 700 + k * 200
        for j in range(7):
            r = 15
            d.ellipse([x - r, 40 + j * 38 - r + abs(k - 3.5) * 14, x + r, 40 + j * 38 + r + abs(k - 3.5) * 14], fill=((255, 150, 30), (255, 190, 50))[j % 2] + (235,))
    _marigold_string(d, rng, cx - 780, cx + 780, 20, 150, 46)
    for dx in (-760, 760):  # diyas
        _glow(layer, cx + dx, H2 - 120, 90, 90, (255, 190, 90), 170)
        d = ImageDraw.Draw(layer)
        d.pieslice([cx + dx - 60, H2 - 150, cx + dx + 60, H2 - 60], 0, 180, fill=(210, 120, 40, 255))
        d.ellipse([cx + dx - 12, H2 - 205, cx + dx + 12, H2 - 150], fill=(255, 220, 120, 255))
    _petals(d, rng, (255, 170, 60), 26, (160, 120, W2 - 160, H2 - 120))
    _couple(layer, spec, "dance", (255, 214, 140), garland=True)


SCENES = {"royal": scene_royal, "moon": scene_moon, "garden": scene_garden, "wedding": scene_wedding}


def cameo(kind: str, radius: int = 110) -> Image.Image:
    """A small round picture of a legendary love story (drawn, 4x then shrunk)."""
    k = 4
    R = radius * k
    img = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
    inner = Image.new("RGBA", img.size, (0, 0, 0, 255))
    d = ImageDraw.Draw(inner)
    if kind == "taj":
        for y in range(2 * R):  # dusk sky
            t = y / (2 * R)
            d.line([(0, y), (2 * R, y)], fill=(int(250 - 90 * t), int(170 - 90 * t), int(120 + 20 * t), 255))
        d.ellipse([R * 1.25, R * 0.35, R * 1.55, R * 0.65], fill=(255, 236, 190, 255))
        white = (250, 244, 236, 255)
        base_y = R * 1.45
        d.rectangle([R * 0.55, base_y - R * 0.5, R * 1.45, base_y], fill=white)  # body
        d.pieslice([R * 0.7, base_y - R * 1.08, R * 1.3, base_y - R * 0.2], 180, 360, fill=white)  # dome
        d.polygon([(R, base_y - R * 1.3), (R * 0.97, base_y - R * 1.08), (R * 1.03, base_y - R * 1.08)], fill=white)
        d.pieslice([R * 0.88, base_y - R * 0.62, R * 1.12, base_y - R * 0.1], 180, 360, fill=(120, 80, 90, 255))
        for mx in (R * 0.42, R * 1.58):  # minarets
            d.rectangle([mx - R * 0.035, base_y - R * 0.85, mx + R * 0.035, base_y], fill=white)
            d.pieslice([mx - R * 0.06, base_y - R * 0.93, mx + R * 0.06, base_y - R * 0.8], 180, 360, fill=white)
        d.rectangle([0, base_y, 2 * R, 2 * R], fill=(70, 90, 140, 255))  # reflecting pool
        d.rectangle([R * 0.55, base_y + R * 0.04, R * 1.45, base_y + R * 0.3], fill=(190, 190, 210, 120))
    elif kind == "desert":
        for y in range(2 * R):
            t = y / (2 * R)
            d.line([(0, y), (2 * R, y)], fill=(int(18 + 30 * t), int(24 + 40 * t), int(70 + 40 * t), 255))
        d.ellipse([R * 0.6, R * 0.25, R * 1.1, R * 0.75], fill=(250, 244, 220, 255))
        d.ellipse([R * 0.78, R * 0.18, R * 1.3, R * 0.7], fill=(30, 40, 90, 255))
        d.polygon([(0, 2 * R * 0.78), (R * 0.7, R * 1.25), (R * 1.4, R * 1.5), (2 * R, R * 1.3), (2 * R, 2 * R), (0, 2 * R)], fill=(214, 160, 96, 255))
        d.polygon([(0, 2 * R * 0.9), (R * 1.0, R * 1.6), (2 * R, 2 * R * 0.85), (2 * R, 2 * R), (0, 2 * R)], fill=(170, 112, 64, 255))
        for sx, sy in ((1.4, 0.4), (1.65, 0.7), (0.4, 0.5), (1.2, 0.9), (1.8, 0.3)):
            _star(d, sx * R, sy * R, R * 0.05, (255, 255, 255, 230))
        d.rectangle([R * 1.55, R * 1.0, R * 1.58, R * 1.35], fill=(40, 30, 30, 255))  # palm
        for a in (-60, -20, 20, 60):
            ex, ey = R * 1.565 + math.sin(math.radians(a)) * R * 0.22, R * 1.0 - math.cos(math.radians(a)) * R * 0.08
            d.line([(R * 1.565, R * 1.0), (ex, ey)], fill=(40, 30, 30, 255), width=int(R * 0.025))
    else:  # balcony
        for y in range(2 * R):
            t = y / (2 * R)
            d.line([(0, y), (2 * R, y)], fill=(int(255 - 40 * t), int(190 - 90 * t), int(190 - 60 * t), 255))
        d.rectangle([R * 0.5, R * 0.3, R * 1.5, 2 * R], fill=(150, 110, 100, 255))  # tower
        d.pieslice([R * 0.82, R * 0.45, R * 1.18, R * 1.0], 180, 360, fill=(60, 30, 50, 255))
        d.rectangle([R * 0.82, R * 0.72, R * 1.18, R * 1.1], fill=(60, 30, 50, 255))
        d.rectangle([R * 0.62, R * 1.18, R * 1.38, R * 1.26], fill=(90, 60, 60, 255))  # balcony slab
        for bx in range(7):
            d.rectangle([R * 0.64 + bx * R * 0.115, R * 1.26, R * 0.66 + bx * R * 0.115 + R * 0.03, R * 1.5], fill=(90, 60, 60, 255))
        for rx, ry in ((0.7, 1.15), (0.95, 1.12), (1.25, 1.14), (0.5, 1.7), (1.5, 1.65)):
            d.ellipse([R * rx - R * 0.07, R * ry - R * 0.07, R * rx + R * 0.07, R * ry + R * 0.07], fill=(220, 40, 80, 255))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * R - 1, 2 * R - 1], fill=255)
    img.paste(inner, (0, 0), mask)
    return img.resize((2 * radius, 2 * radius), Image.LANCZOS)


def paste_cameo(canvas, spec, center, radius=105):
    c = cameo(spec["cameo"], radius)
    d = ImageDraw.Draw(canvas)
    x, y = center
    d.ellipse([x - radius - 10, y - radius - 10, x + radius + 10, y + radius + 10], fill=spec["bg"][1])
    canvas.paste(c, (x - radius, y - radius), c)
    d.ellipse([x - radius - 5, y - radius - 5, x + radius + 5, y + radius + 5], outline=spec["line"], width=3)
    d.ellipse([x - radius - 14, y - radius - 14, x + radius + 14, y + radius + 14], outline=spec["line"] + (110,), width=1) if False else None
    f = _font("Poppins-Medium.ttf", 19)
    label = spec["story"]
    d.text((x - d.textlength(label, font=f) / 2, y + radius + 18), label, font=f, fill=spec["dim"])
    f2 = _font("Poppins-Light.ttf", 16)
    sub = "LEGENDARY LOVE" if spec["cameo"] != "taj" else "THE TAJ MAHAL"
    d.text((x - d.textlength(sub, font=f2) / 2, y + radius + 44), sub, font=f2, fill=spec["dim"])


# ----------------------------------------------------------------------------
# The card
# ----------------------------------------------------------------------------


def _hearts(draw, size, color, seed, keep_out, count=26):
    rng = random.Random(seed)
    w, h = size
    placed = 0
    while placed < count:
        x, y = rng.randint(70, w - 70), rng.randint(70, h - 70)
        if any(r[0] < x < r[2] and r[1] < y < r[3] for r in keep_out):
            continue
        s = rng.choice([12, 16, 22, 30, 42])
        if rng.random() < 0.5:
            heart(draw, x, y, s, fill=color + (rng.randint(40, 110),), width=0)
        else:
            heart(draw, x, y, s, outline=color + (rng.randint(90, 170),), width=2)
        placed += 1


def _love_divider(draw, cx, y, half, color):
    draw.line([(cx - half, y), (cx - 30, y)], fill=color + (255,), width=2)
    draw.line([(cx + 30, y), (cx + half, y)], fill=color + (255,), width=2)
    heart(draw, cx, y - 2, 20, fill=color + (255,), width=0)
    for dx in (-half, half):
        draw.ellipse([cx + dx - 4, y - 4, cx + dx + 4, y + 4], fill=color + (255,))


def _heart_mask_paste(canvas, cx, cy, size, stops):
    big = int(size * 2)
    pad = 60
    mask = Image.new("L", ((big + 2 * pad) * 2, (300 + 2 * pad) * 2), 0)
    ImageDraw.Draw(mask).polygon(heart_points((big + 2 * pad) * 2 // 2, (300 + 2 * pad), big, 64), fill=255)
    mask = mask.resize((big + 2 * pad, 300 + 2 * pad), Image.LANCZOS)
    x0, y0 = int(cx - big / 2 - pad), int(cy - 150 - pad)
    glow = mask.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.6))
    canvas.paste(Image.new("RGB", mask.size, stops[1]), (x0, y0), glow)
    gradient = cards._vertical_gradient(mask.size, [stops[0], stops[1], stops[2]])
    canvas.paste(gradient, (x0, y0), mask)


def _baseline_center(probe, text, font, baseline):
    """The centre-y that puts this text's baseline at `baseline`."""
    left, top, right, bottom = probe.textbbox((0, 0), text, font=font, anchor="ls")
    return int(baseline + (top + bottom) / 2)


def _couple_names(canvas, first, second, cy, stops, max_width=900):
    """Both names on one line with a heart between; stacked if they are long."""
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    mid = canvas.width // 2
    chrome = _chrome(stops)
    for size in range(150, 66, -6):
        fa, fb = _name_font(first, size), _name_font(second, size)
        wa, wb = probe.textlength(first, font=fa), probe.textlength(second, font=fb)
        gap = size * 0.95
        total = wa + wb + gap
        if total <= max_width:
            left = mid - total / 2
            baseline = cy + int(size * 0.32)
            _gradient_text(canvas, [first], fa, (int(left + wa / 2), _baseline_center(probe, first, fa, baseline)), chrome, 0)
            _gradient_text(canvas, [second], fb, (int(left + wa + gap + wb / 2), _baseline_center(probe, second, fb, baseline)), chrome, 0)
            _heart_mask_paste(canvas, left + wa + gap / 2, baseline - size * 0.28, size * 0.36, stops)
            return
    size = 84
    fa, fb = _name_font(first, size), _name_font(second, size)
    _gradient_text(canvas, [first], fa, (mid, _baseline_center(probe, first, fa, cy - 50)), chrome, 0)
    _gradient_text(canvas, [second], fb, (mid, _baseline_center(probe, second, fb, cy + 110)), chrome, 0)
    _heart_mask_paste(canvas, mid, cy + 28, 40, stops)


def _custom_scene(style):
    """assets/couple-<style>.png (a real, licensed picture) replaces the drawing."""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", f"couple-{style}.png")
    if os.path.exists(path):
        try:
            return Image.open(path).convert("RGBA")
        except Exception:  # noqa: BLE001
            return None
    return None


def _initials(canvas, first, second, y, spec):
    """A small matching monogram under the names: A  \u2665  K between thin rules."""
    d = ImageDraw.Draw(canvas)
    f = _font("Poppins-Medium.ttf", 30)
    a, b = first[:1].upper(), second[:1].upper()
    mid = canvas.width // 2
    text = f"{a}   &   {b}"
    tw = d.textlength(text, font=f)
    d.text((mid - tw / 2, y - 18), text, font=f, fill=spec["dim"])
    for sign in (-1, 1):
        x0 = mid + sign * (tw / 2 + 24)
        d.line([(x0, y), (x0 + sign * 190, y)], fill=spec["line"], width=2)
        d.ellipse([x0 + sign * 190 - 4, y - 4, x0 + sign * 190 + 4, y + 4], fill=spec["line"])


def _frame_for(style, draw, size, line):
    if style == "royal":
        cards._frame_scallop(draw, size, line)
    elif style == "moon":
        cards._frame_celestial(draw, size, line)
    elif style == "garden":
        cards._frame_floral(draw, size, line)
    else:  # wedding: double gold border with lotus-like corners
        w, h = size
        draw.rounded_rectangle([46, 46, w - 46, h - 46], radius=26, outline=line, width=5)
        draw.rounded_rectangle([70, 70, w - 70, h - 70], radius=14, outline=line + (150,), width=2)
        _corners(draw, size, 96, line)


def _render_classic(first: str, second: str, style: str = "royal", headline: str | None = None, subline: str | None = None, date: str | None = None) -> bytes:
    spec = CLASSIC_STYLES[style]
    first = clean_card_name(first) or "Aria"
    second = clean_card_name(second) or "Kabir"
    width, height = CARD_SIZE
    seed = sum(map(ord, first + second))
    canvas = _radial(CARD_SIZE, *spec["bg"])
    layer = Image.new("RGBA", CARD_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    line = spec["line"]
    _hearts(draw, CARD_SIZE, line, seed, [(60, 225, width - 60, 835), (60, 835, width - 60, 1235), (200, 120, width - 200, 232)])
    _frame_for(style, draw, CARD_SIZE, line)
    label_font = _font("Poppins-Medium.ttf", 30)
    label = headline or ("W E D D I N G   I N V I T A T I O N" if style == "wedding" else "B L O O M O R A")
    draw.text(((width - draw.textlength(label, font=label_font)) / 2, 140), label, font=label_font, fill=spec["dim"] + (255,))
    _love_divider(draw, width // 2, 205, 250, line)
    _love_divider(draw, width // 2, height - 262, 250, line)
    tag_font = _font("Poppins-Light.ttf", 24)
    tag = subline or spec["tag"]
    draw.text(((width - draw.textlength(tag, font=tag_font)) / 2, height - 218), tag, font=tag_font, fill=spec["dim"] + (255,))
    serial = (date.upper() if date else "N\u00ba %04d  \u00b7  %s" % (seed * 7 % 10000, "WEDDING EDITION" if style == "wedding" else "LOVE EDITION"))
    sf = _font("Poppins-Light.ttf", 22)
    draw.text(((width - draw.textlength(serial, font=sf)) / 2, height - 170), serial, font=sf, fill=spec["dim"] + (190,))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    _bokeh(canvas, spec["glow"], seed)
    _vignette(canvas, 0.45)

    scene = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    custom = _custom_scene(style)
    if custom is not None:
        scene = custom.resize((W2, H2), Image.LANCZOS)
    else:
        SCENES[style](scene, spec, random.Random(seed))
    scene = scene.resize((width, H2 // SS), Image.LANCZOS)
    fade = Image.new("L", scene.size, 255)  # let the bottom melt into the card
    fd = ImageDraw.Draw(fade)
    for k in range(70):
        fd.line([(0, scene.height - 1 - k), (width, scene.height - 1 - k)], fill=int(255 * k / 70))
    for k in range(50):
        fd.line([(0, k), (width, k)], fill=int(255 * k / 50))
    scene.putalpha(ImageChops.multiply(scene.getchannel("A"), fade))
    canvas.paste(scene, (0, 222), scene)

    if spec.get("cameo"):
        paste_cameo(canvas, spec, (205, 345))
    _glass_panel(canvas, [96, 878, width - 96, 1096], line)
    _couple_names(canvas, first, second, 955, spec["text"])
    _initials(canvas, first, second, 1050, spec)
    _flare(canvas, 150, 915, 40, spec["text"][0])
    out = io.BytesIO()
    canvas.save(out, "PNG", optimize=True)
    return out.getvalue()


import art_cards  # noqa: E402
import wedding_card  # noqa: E402

COUPLE_STYLES = {key: {"label": spec["label"]} for key, spec in art_cards.ART.items()}
COUPLE_STYLES["wedding"] = {"label": "💍 Royal Wedding"}


def render_couple_card(first: str, second: str, style: str = "gold", headline: str | None = None, subline: str | None = None, date: str | None = None) -> bytes:
    """Gold / silver / emerald / rose love cards and the Royal Wedding card."""
    if style == "wedding":
        return wedding_card.render_wedding_card(first, second, _couple_names, _initials, date)
    first = clean_card_name(first) or "Aria"
    second = clean_card_name(second) or "Kabir"
    return art_cards.render_art_card(first, second, style, _couple_names, _initials, subline)


def render_couple_collage(first: str, second: str) -> bytes:
    keys = list(COUPLE_STYLES)
    cols, thumb, pad, head = 3, (380, 475), 22, 110
    rows = (len(keys) + cols - 1) // cols
    width = cols * thumb[0] + (cols + 1) * pad
    height = head + rows * (thumb[1] + 70) + pad
    sheet = _radial((width, height), (44, 20, 36), (10, 6, 12))
    draw = ImageDraw.Draw(sheet)
    tf, lf = _font("Poppins-Medium.ttf", 34), _font("Poppins-Light.ttf", 26)
    title = "C H O O S E   Y O U R   L O V E   C A R D"
    draw.text(((width - draw.textlength(title, font=tf)) / 2, 36), title, font=tf, fill=(236, 190, 150))
    for index, key in enumerate(keys):
        image = Image.open(io.BytesIO(render_couple_card(first, second, key))).convert("RGB").resize(thumb, Image.LANCZOS)
        x = pad + (index % cols) * (thumb[0] + pad)
        y = head + (index // cols) * (thumb[1] + 70)
        sheet.paste(image, (x, y))
        draw.rectangle([x - 1, y - 1, x + thumb[0], y + thumb[1]], outline=(236, 190, 150), width=1)
        label = f"{index + 1}  {key.upper()}"
        draw.text((x + (thumb[0] - draw.textlength(label, font=lf)) / 2, y + thumb[1] + 16), label, font=lf, fill=(236, 190, 150))
    out = io.BytesIO()
    sheet.save(out, "JPEG", quality=88)
    return out.getvalue()
