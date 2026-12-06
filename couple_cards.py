"""Couple cards: two names, a boy and a girl, and a love-filled theme.

Five different cards, each with its own scene, pose and palette. The people
are drawn as elegant silhouettes with Pillow (no image files needed).
"""

import io
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import cards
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

COUPLE_STYLES = {
    "royal": {
        "label": "👑 Royal Romance", "bg": ((92, 12, 34), (20, 3, 10)),
        "text": ((255, 238, 200), (240, 196, 120), (176, 120, 50)),
        "line": (226, 180, 100), "dim": (206, 160, 112), "fig": (18, 4, 10), "glow": (255, 190, 120),
        "tag": "T W O   H E A R T S ,   O N E   C R O W N",
    },
    "moon": {
        "label": "🌙 Moonlit Love", "bg": ((28, 34, 92), (5, 7, 24)),
        "text": ((255, 255, 255), (214, 224, 250), (150, 166, 214)),
        "line": (196, 208, 240), "dim": (150, 164, 206), "fig": (6, 8, 26), "glow": (180, 200, 255),
        "tag": "U N D E R   T H E   S A M E   M O O N",
    },
    "garden": {
        "label": "🌹 Rose Garden", "bg": ((255, 240, 238), (244, 210, 214)),
        "text": ((236, 150, 150), (190, 84, 108), (128, 44, 70)),
        "line": (190, 84, 108), "dim": (180, 108, 124), "fig": (96, 30, 54), "glow": (255, 214, 214),
        "tag": "L O V E   I N   B L O O M",
    },
    "rings": {
        "label": "💍 Forever Rings", "bg": ((44, 40, 46), (4, 4, 6)),
        "text": ((255, 252, 240), (226, 214, 190), (166, 150, 120)),
        "line": (214, 198, 160), "dim": (150, 140, 116), "fig": (232, 220, 196), "glow": (150, 130, 90),
        "tag": "A L W A Y S   A N D   F O R E V E R",
    },
    "sunset": {
        "label": "🌅 Sunset Dance", "bg": ((255, 150, 96), (92, 24, 80)),
        "text": ((255, 250, 232), (255, 222, 170), (230, 158, 96)),
        "line": (255, 226, 176), "dim": (255, 214, 170), "fig": (52, 12, 52), "glow": (255, 214, 140),
        "tag": "D A N C I N G   I N T O   F O R E V E R",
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
# People (silhouettes). Coordinates are in pixels of the 2x layer.
# ----------------------------------------------------------------------------


def spline(points, per=8):
    """Closed Catmull-Rom curve through the points: smooth, flowing outlines."""
    n = len(points)
    out = []
    for k in range(n):
        p0, p1, p2, p3 = points[(k - 1) % n], points[k], points[(k + 1) % n], points[(k + 2) % n]
        for s in range(per):
            t = s / per
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[a]) + (-p0[a] + p2[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t2 + (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * t3)
                for a in (0, 1)
            ))
    return out


def _shape(d, x, base, H, rel, fill, lean=0.0):
    """Draw a smooth closed shape given as (dx, height-fraction) points."""
    pts = [(x + dx * H + lean * H * f ** 1.6, base - f * H) for dx, f in rel]
    d.polygon(spline(pts), fill=fill)


def _taper(d, a, b, wa, wb, fill):
    """A limb that gets thinner from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length, dx / length
    d.polygon([(a[0] + nx * wa / 2, a[1] + ny * wa / 2), (b[0] + nx * wb / 2, b[1] + ny * wb / 2),
               (b[0] - nx * wb / 2, b[1] - ny * wb / 2), (a[0] - nx * wa / 2, a[1] - ny * wa / 2)], fill=fill)
    for p, w in ((a, wa), (b, wb)):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=fill)


def boy(d, x, base, H, fill, lean=0.0, seated=False):
    def lx(frac):  # lean grows towards the head
        return x + lean * H * frac ** 1.6

    hip_y = base - 0.50 * H
    # trousers: thigh + calf, slightly apart, then shoes
    for side in (-1, 1):
        hip = (lx(0.5) + side * 0.045 * H, hip_y)
        knee = (x + side * 0.05 * H, base - 0.26 * H)
        ankle = (x + side * 0.062 * H, base - 0.03 * H)
        _taper(d, hip, knee, 0.095 * H, 0.07 * H, fill)
        _taper(d, knee, ankle, 0.07 * H, 0.052 * H, fill)
        d.ellipse([ankle[0] - 0.045 * H + side * 0.015 * H, ankle[1] - 0.012 * H, ankle[0] + 0.07 * H + side * 0.015 * H, ankle[1] + 0.03 * H], fill=fill)
    # jacket with broad shoulders and a narrower waist
    _shape(d, x, base, H, [
        (-0.055, 0.855), (-0.125, 0.815), (-0.138, 0.76), (-0.118, 0.64), (-0.092, 0.54), (-0.092, 0.455),
        (0.092, 0.455), (0.092, 0.54), (0.118, 0.64), (0.138, 0.76), (0.125, 0.815), (0.055, 0.855),
    ], fill, lean)
    hx, head_y = lx(0.94), base - 0.915 * H
    d.rectangle([lx(0.85) - 0.028 * H, base - 0.89 * H, lx(0.85) + 0.028 * H, base - 0.83 * H], fill=fill)
    d.ellipse([hx - 0.064 * H, head_y - 0.076 * H, hx + 0.064 * H, head_y + 0.076 * H], fill=fill)
    hair = [(-0.07, 0.0), (-0.066, -0.06), (0.0, -0.095), (0.07, -0.07), (0.075, 0.0), (0.05, -0.035), (-0.01, -0.055), (-0.05, -0.02)]
    d.polygon(spline([(hx + dx * H, head_y + dy * H) for dx, dy in hair]), fill=fill)
    return {
        "shoulder_l": (lx(0.8) - 0.122 * H, base - 0.77 * H),
        "shoulder_r": (lx(0.8) + 0.122 * H, base - 0.77 * H),
        "hip": (lx(0.5), hip_y), "head": (hx, head_y), "H": H,
    }


def girl(d, x, base, H, fill, lean=0.0, flare=1.0):
    def lx(frac):
        return x + lean * H * frac ** 1.6

    hx, head_y = lx(0.94), base - 0.895 * H
    # long wavy hair behind the shoulders
    pts = [(-0.07, 0.0), (-0.05, -0.085), (0.02, -0.1), (0.08, -0.06), (0.095, 0.04), (0.12, 0.16), (0.135, 0.27),
           (0.1, 0.34), (0.04, 0.3), (0.0, 0.22), (-0.05, 0.19), (-0.085, 0.1)]
    d.polygon(spline([(hx + dx * H, head_y + dy * H) for dx, dy in pts]), fill=fill)
    d.ellipse([hx - 0.058 * H, head_y - 0.07 * H, hx + 0.058 * H, head_y + 0.07 * H], fill=fill)
    d.rectangle([lx(0.85) - 0.02 * H, base - 0.87 * H, lx(0.85) + 0.02 * H, base - 0.8 * H], fill=fill)
    # fitted bodice + flowing skirt in one smooth outline
    hem = flare
    rel = [
        (-0.045, 0.835), (-0.075, 0.79), (-0.062, 0.7), (-0.042, 0.62), (-0.046, 0.585),
        (-0.085, 0.47), (-0.13 * hem, 0.30), (-0.2 * hem, 0.115),
        (-0.11 * hem, 0.082), (-0.02, 0.105), (0.07 * hem, 0.078), (0.16 * hem, 0.1), (0.205 * hem, 0.115),
        (0.13 * hem, 0.30), (0.085, 0.47), (0.046, 0.585), (0.042, 0.62), (0.062, 0.7), (0.075, 0.79), (0.045, 0.835),
    ]
    _shape(d, x, base, H, rel, fill, lean)
    for side in (-1, 1):
        _taper(d, (x + side * 0.03 * H, base - 0.1 * H), (x + side * 0.038 * H, base - 0.025 * H), 0.034 * H, 0.026 * H, fill)
        d.ellipse([x + side * 0.038 * H - 0.03 * H, base - 0.03 * H, x + side * 0.038 * H + 0.045 * H, base + 0.005 * H], fill=fill)
    return {
        "shoulder_l": (lx(0.8) - 0.072 * H, base - 0.78 * H),
        "shoulder_r": (lx(0.8) + 0.072 * H, base - 0.78 * H),
        "waist": (lx(0.6), base - 0.6 * H), "head": (hx, head_y), "H": H,
    }


def arm(d, shoulder, hand, fill, H, bend=0.06):
    """Two-segment tapered arm with a gentle elbow and a small hand."""
    mx, my = (shoulder[0] + hand[0]) / 2, (shoulder[1] + hand[1]) / 2
    dx, dy = hand[0] - shoulder[0], hand[1] - shoulder[1]
    length = math.hypot(dx, dy) or 1
    elbow = (mx - dy / length * bend * H, my + dx / length * bend * H)
    _taper(d, shoulder, elbow, 0.058 * H, 0.046 * H, fill)
    _taper(d, elbow, hand, 0.046 * H, 0.036 * H, fill)
    r = 0.03 * H
    d.ellipse([hand[0] - r, hand[1] - r, hand[0] + r, hand[1] + r], fill=fill)


# ----------------------------------------------------------------------------
# Scenes: each draws a boy and a girl in its own pose on the 2x layer
# ----------------------------------------------------------------------------

W2, H2 = CARD_SIZE[0] * SS, 640 * SS  # illustration layer (placed at y = 230 on the card)
BASE = H2 - 70 * SS
FIG = 880 * SS // SS * 1  # figure height in layer pixels (~880)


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


def scene_royal(layer, spec, rng):
    d = ImageDraw.Draw(layer)
    cx = W2 // 2
    _glow(layer, cx, H2 * 0.5, 620, 520, spec["glow"], 120)
    heart(d, cx, H2 * 0.40, 520, outline=spec["line"] + (170,), width=5)
    heart(d, cx, H2 * 0.40, 600, outline=spec["line"] + (80,), width=2)
    # crown on top of the big heart
    cards._crown(d, cx, int(H2 * 0.40 - 520 * 0.62), spec["line"])
    d = ImageDraw.Draw(layer)
    _petals(d, rng, (255, 120, 140), 26, (100, 100, W2 - 100, H2 - 100))
    H = FIG
    b = boy(d, cx - 190, BASE, H, spec["fig"] + (255,), lean=0.06)
    g = girl(d, cx + 190, BASE, H, spec["fig"] + (255,), lean=-0.06)
    meet = (cx, BASE - 0.50 * H)
    arm(d, b["shoulder_r"], meet, spec["fig"] + (255,), H)
    arm(d, g["shoulder_l"], meet, spec["fig"] + (255,), H)
    arm(d, b["shoulder_l"], (b["shoulder_l"][0] - 0.02 * H, BASE - 0.46 * H), spec["fig"] + (255,), H)
    arm(d, g["shoulder_r"], (g["shoulder_r"][0] + 0.05 * H, BASE - 0.50 * H), spec["fig"] + (255,), H)


def scene_moon(layer, spec, rng):
    d = ImageDraw.Draw(layer)
    cx = W2 // 2
    # big crescent moon
    mx, my, r = cx, int(H2 * 0.52), 560
    _glow(layer, mx, my, r * 1.3, r * 1.2, spec["glow"], 80)
    d = ImageDraw.Draw(layer)
    d.ellipse([mx - r, my - r, mx + r, my + r], fill=(250, 244, 220, 255))
    d.ellipse([mx - r + 190, my - r - 40, mx + r + 190, my + r - 40], fill=(0, 0, 0, 0))
    for _ in range(28):
        x, y = rng.randint(80, W2 - 80), rng.randint(60, H2 - 220)
        _star(d, x, y, rng.choice([8, 12, 18, 26]), (255, 255, 255, rng.randint(120, 230)))
    H = FIG
    b = boy(d, cx - 150, BASE, H, spec["fig"] + (255,), lean=0.04)
    g = girl(d, cx + 160, BASE, H, spec["fig"] + (255,), lean=-0.08)
    # his arm around her shoulders, her hand on his chest
    arm(d, b["shoulder_r"], (g["shoulder_r"][0] - 0.02 * H, g["shoulder_r"][1] + 0.01 * H), spec["fig"] + (255,), H, bend=-0.02)
    arm(d, g["shoulder_l"], (b["shoulder_r"][0] - 0.02 * H, b["shoulder_r"][1] + 0.1 * H), spec["fig"] + (255,), H)
    arm(d, b["shoulder_l"], (b["shoulder_l"][0] - 0.02 * H, BASE - 0.46 * H), spec["fig"] + (255,), H)
    arm(d, g["shoulder_r"], (g["shoulder_r"][0] + 0.03 * H, BASE - 0.5 * H), spec["fig"] + (255,), H)


def scene_garden(layer, spec, rng):
    d = ImageDraw.Draw(layer)
    cx = W2 // 2
    # arch of roses shaped like a heart
    pts = heart_points(cx, H2 * 0.42, 600, 90)
    palette = [(214, 92, 118), (240, 140, 150), (255, 190, 196), (178, 52, 84)]
    for i, (x, y) in enumerate(pts):
        r = rng.randint(28, 46)
        col = palette[i % 4]
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (235,))
        d.ellipse([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55], outline=(255, 235, 235, 190), width=3)
        cards._leaf(d, x + r, y - r * 0.4, rng.random() * math.tau, (96, 140, 96), 46, 18, 1.0)
    H = FIG
    b = boy(d, cx - 190, BASE, H, spec["fig"] + (255,), lean=0.02)
    g = girl(d, cx + 190, BASE, H, spec["fig"] + (255,), lean=-0.02)
    meet = (cx, BASE - 0.52 * H)
    arm(d, b["shoulder_r"], meet, spec["fig"] + (255,), H)
    arm(d, g["shoulder_l"], meet, spec["fig"] + (255,), H)
    arm(d, b["shoulder_l"], (b["shoulder_l"][0] - 0.03 * H, BASE - 0.46 * H), spec["fig"] + (255,), H)
    # she holds a bouquet
    hand = (g["shoulder_r"][0] + 0.08 * H, BASE - 0.56 * H)
    arm(d, g["shoulder_r"], hand, spec["fig"] + (255,), H)
    for k, col in enumerate(palette):
        a = math.tau * k / 4
        d.ellipse([hand[0] + math.cos(a) * 24 - 24, hand[1] - 40 + math.sin(a) * 24 - 24, hand[0] + math.cos(a) * 24 + 24, hand[1] - 40 + math.sin(a) * 24 + 24], fill=col + (255,))
    _petals(d, rng, (232, 120, 140), 24, (100, 100, W2 - 100, H2 - 120))


def scene_rings(layer, spec, rng):
    d = ImageDraw.Draw(layer)
    cx = W2 // 2
    _glow(layer, cx, H2 * 0.62, 560, 420, spec["glow"], 90)
    d = ImageDraw.Draw(layer)
    f = spec["fig"] + (255,)
    Hb, Hg = FIG * 0.98, FIG * 0.90
    b = boy(d, cx - 70, BASE, Hb, f, lean=0.035)
    g = girl(d, cx + 60, BASE, Hg, f, lean=-0.07, flare=0.9)
    # he holds her waist, she reaches around his neck
    arm(d, b["shoulder_l"], (g["waist"][0] - 0.1 * Hg, g["waist"][1] + 0.05 * Hg), f, Hb, bend=0.03)
    arm(d, b["shoulder_r"], (g["waist"][0] + 0.12 * Hg, g["waist"][1] + 0.03 * Hg), f, Hb, bend=-0.03)
    arm(d, g["shoulder_l"], (b["shoulder_r"][0] - 0.02 * Hb, b["shoulder_r"][1] - 0.03 * Hb), f, Hg, bend=-0.04)
    arm(d, g["shoulder_r"], (g["shoulder_r"][0] + 0.07 * Hg, g["shoulder_r"][1] + 0.2 * Hg), f, Hg, bend=0.04)
    # two interlocked rings above, with a diamond
    ry = int(H2 * 0.105)
    for dx, col in ((-70, (226, 200, 140, 255)), (70, (240, 226, 190, 255))):
        d.ellipse([cx + dx - 96, ry - 96, cx + dx + 96, ry + 96], outline=col, width=14)
    d.arc([cx - 70 - 96, ry - 96, cx - 70 + 96, ry + 96], 300, 60, fill=(240, 226, 190, 255), width=14)
    cards._gem(d, cx + 70, ry - 112, 40, (255, 255, 255))
    heart(d, cx, ry + 6, 48, fill=(255, 120, 140, 230), width=0)
    for _ in range(34):
        _star(d, rng.randint(80, W2 - 80), rng.randint(60, H2 - 60), rng.choice([6, 9, 13]), spec["line"] + (rng.randint(70, 170),))


def scene_sunset(layer, spec, rng):
    d = ImageDraw.Draw(layer)
    cx = W2 // 2
    sx, sy, sr = cx, int(H2 * 0.50), 470
    _glow(layer, sx, sy, sr * 1.5, sr * 1.3, (255, 200, 130), 120)
    d = ImageDraw.Draw(layer)
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 226, 160, 255))
    for k in range(7):  # sun stripes
        y = sy + 40 + k * 46
        d.rectangle([sx - sr, y, sx + sr, y + 8 + k * 3], fill=(0, 0, 0, 0))
    for _ in range(9):  # sky lanterns (behind the dancers)
        x, y = rng.randint(120, W2 - 120), rng.randint(40, int(H2 * 0.40))
        _glow(layer, x, y, 60, 60, (255, 190, 100), 90)
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle([x - 14, y - 20, x + 14, y + 20], radius=8, fill=(255, 200, 120, 235))
    # hill
    d.ellipse([-300, BASE - 70, W2 + 300, H2 + 700], fill=spec["fig"] + (255,))
    H = FIG * 0.94
    f = spec["fig"] + (255,)
    base = BASE - 20
    b = boy(d, cx - 150, base, H, f, lean=0.05)
    g = girl(d, cx + 160, base, H, f, lean=-0.05, flare=1.45)
    top = (cx + 6, base - 1.04 * H)
    arm(d, b["shoulder_r"], top, f, H, bend=-0.05)
    arm(d, g["shoulder_l"], top, f, H, bend=-0.05)
    arm(d, b["shoulder_l"], g["waist"], f, H, bend=0.03)
    arm(d, g["shoulder_r"], (g["shoulder_r"][0] + 0.18 * H, base - 0.62 * H), f, H, bend=0.05)


SCENES = {
    "royal": scene_royal, "moon": scene_moon, "garden": scene_garden,
    "rings": scene_rings, "sunset": scene_sunset,
}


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


def _frame_for(style, draw, size, line):
    w, h = size
    if style == "royal":
        cards._frame_scallop(draw, size, line)
    elif style == "moon":
        cards._frame_celestial(draw, size, line)
    elif style == "garden":
        cards._frame_floral(draw, size, line)
    elif style == "rings":
        cards._frame_monogram(draw, size, line)
    else:  # sunset: soft arch
        draw.rounded_rectangle([52, 52, w - 52, h - 52], radius=170, outline=line, width=3)
        draw.rounded_rectangle([76, 76, w - 76, h - 76], radius=150, outline=line + (110,), width=1)


def render_couple_card(first: str, second: str, style: str = "royal") -> bytes:
    spec = COUPLE_STYLES[style]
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
    label = "B L O O M O R A"
    draw.text(((width - draw.textlength(label, font=label_font)) / 2, 140), label, font=label_font, fill=spec["dim"] + (255,))
    _love_divider(draw, width // 2, 205, 250, line)
    _love_divider(draw, width // 2, height - 262, 250, line)
    tag_font = _font("Poppins-Light.ttf", 24)
    tag = spec["tag"]
    draw.text(((width - draw.textlength(tag, font=tag_font)) / 2, height - 218), tag, font=tag_font, fill=spec["dim"] + (255,))
    serial = "N\u00ba %04d  \u00b7  LOVE EDITION" % (seed * 7 % 10000)
    sf = _font("Poppins-Light.ttf", 22)
    draw.text(((width - draw.textlength(serial, font=sf)) / 2, height - 170), serial, font=sf, fill=spec["dim"] + (190,))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    _bokeh(canvas, spec["glow"], seed)
    _vignette(canvas, 0.45)

    scene = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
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

    _glass_panel(canvas, [96, 888, width - 96, 1078], line)
    _couple_names(canvas, first, second, 975, spec["text"])
    _flare(canvas, 150, 925, 40, spec["text"][0])
    out = io.BytesIO()
    canvas.save(out, "PNG", optimize=True)
    return out.getvalue()


def render_couple_collage(first: str, second: str) -> bytes:
    keys = list(COUPLE_STYLES)
    cols, thumb, pad, head = 3, (400, 500), 24, 110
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
