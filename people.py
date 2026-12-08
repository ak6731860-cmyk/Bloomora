"""A boy and a girl drawn in profile, as clean black silhouettes.

Both are outlined once with proper proportions (head with nose, lips and chin,
neck, shoulders, chest, waist, hips, legs; or a fitted bodice and a long gown).
Poses rotate them, then add arms and hands.
"""

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from figures import spline

BLACK = (9, 6, 11, 255)

# (x, y) in fractions of the figure's height, y from the top, facing right
BOY = [
    (-0.043, 0.075), (-0.040, 0.030), (-0.010, 0.006), (0.030, 0.003), (0.062, 0.020), (0.072, 0.045), (0.071, 0.062),
    (0.088, 0.083), (0.073, 0.090), (0.078, 0.101), (0.071, 0.112), (0.071, 0.124), (0.050, 0.136), (0.040, 0.150),
    (0.052, 0.168), (0.095, 0.205), (0.104, 0.26), (0.092, 0.34), (0.086, 0.45), (0.088, 0.54), (0.070, 0.70),
    (0.060, 0.82), (0.056, 0.93), (0.070, 0.975), (0.118, 0.985), (0.122, 1.0), (-0.035, 1.0), (-0.040, 0.965),
    (-0.046, 0.82), (-0.042, 0.70), (-0.078, 0.55), (-0.092, 0.46), (-0.084, 0.36), (-0.098, 0.26), (-0.112, 0.20),
    (-0.058, 0.165), (-0.044, 0.14), (-0.042, 0.10),
]
BOY_LEG2 = [  # the other leg, a half step forward
    (0.030, 0.50), (0.088, 0.56), (0.086, 0.70), (0.080, 0.83), (0.072, 0.93), (0.092, 0.975), (0.150, 0.985), (0.154, 1.0),
    (0.012, 1.0), (0.010, 0.965), (0.020, 0.84), (0.016, 0.70), (-0.010, 0.55),
]
GIRL = [
    (-0.040, 0.080), (-0.038, 0.030), (-0.008, 0.006), (0.030, 0.004), (0.060, 0.022), (0.068, 0.046), (0.066, 0.063),
    (0.082, 0.084), (0.069, 0.091), (0.078, 0.102), (0.069, 0.113), (0.068, 0.126), (0.048, 0.137), (0.036, 0.150),
    (0.040, 0.172), (0.070, 0.205), (0.088, 0.235), (0.074, 0.275), (0.046, 0.33), (0.066, 0.40), (0.105, 0.52),
    (0.150, 0.70), (0.205, 0.92), (0.215, 0.985), (0.0, 1.0), (-0.20, 0.985), (-0.18, 0.90), (-0.12, 0.68),
    (-0.08, 0.50), (-0.074, 0.40), (-0.052, 0.33), (-0.062, 0.26), (-0.072, 0.21), (-0.040, 0.16), (-0.036, 0.14), (-0.038, 0.10),
]
GIRL_HAIR = [
    (-0.030, 0.030), (0.010, 0.000), (0.055, 0.020), (0.0, 0.05), (-0.060, 0.09), (-0.100, 0.17), (-0.125, 0.27), (-0.118, 0.37),
    (-0.085, 0.395), (-0.07, 0.32), (-0.058, 0.22), (-0.045, 0.12),
]


def _pt(f, ox, top, H, mirror):
    return (ox + (-f[0] if mirror else f[0]) * H, top + f[1] * H)


def _draw(d, pts, ox, top, H, mirror, fill=BLACK):
    d.polygon(spline([_pt(p, ox, top, H, mirror) for p in pts], 7), fill=fill)


def boy(size, ox, feet, H, mirror=False, hair="short"):
    """Return a layer with him standing at x=ox, feet at y=feet."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    top = feet - H
    _draw(d, BOY_LEG2, ox, top, H, mirror)
    _draw(d, BOY, ox, top, H, mirror)
    if hair == "quiff":  # a swept-up front
        _draw(d, [(0.0, 0.01), (0.03, -0.012), (0.075, -0.004), (0.082, 0.026), (0.05, 0.012)], ox, top, H, mirror)
    return layer


def girl(size, ox, feet, H, mirror=True, bun=False):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    top = feet - H
    _draw(d, GIRL_HAIR, ox, top, H, mirror)
    _draw(d, GIRL, ox, top, H, mirror)
    if bun:
        c = _pt((-0.045, -0.005), ox, top, H, mirror)
        r = 0.032 * H
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=BLACK)
    return layer


def at(f, ox, feet, H, mirror):
    """Pixel position of a point given in figure fractions."""
    return _pt(f, ox, feet - H, H, mirror)


def rot(p, pivot, deg):
    a = math.radians(deg)
    dx, dy = p[0] - pivot[0], p[1] - pivot[1]
    return (pivot[0] + dx * math.cos(a) - dy * math.sin(a), pivot[1] + dx * math.sin(a) + dy * math.cos(a))


def turn(layer, deg, pivot):
    """Rotate a layer clockwise by deg (screen coordinates) about pivot."""
    return layer.rotate(-deg, resample=Image.BICUBIC, center=pivot)


def _taper(d, a, b, wa, wb):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    d.polygon([(a[0] + nx * wa / 2, a[1] + ny * wa / 2), (b[0] + nx * wb / 2, b[1] + ny * wb / 2),
               (b[0] - nx * wb / 2, b[1] - ny * wb / 2), (a[0] - nx * wa / 2, a[1] - ny * wa / 2)], fill=BLACK)
    for p, w in ((a, wa), (b, wb)):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=BLACK)


def _curve(points, per=10):
    n = len(points)
    out = []
    for k in range(n - 1):
        p0, p1, p2, p3 = points[max(k - 1, 0)], points[k], points[k + 1], points[min(k + 2, n - 1)]
        for s in range(per):
            t = s / per
            out.append(tuple(0.5 * ((2 * p1[a]) + (-p0[a] + p2[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t + (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    out.append(points[-1])
    return out


def limb(layer, shoulder, elbow, hand, H, w=0.07):
    """A natural arm: smooth, thicker at the shoulder, slim at the wrist, with a hand."""
    d = ImageDraw.Draw(layer)
    c = _curve([shoulder, elbow, hand])
    n = len(c)
    left, right = [], []
    for i, (x, y) in enumerate(c):
        a, b = c[max(i - 1, 0)], c[min(i + 1, n - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        u = i / (n - 1)
        width = (w * (1 - u) + w * 0.62 * u) * H * (1.08 if 0.3 < u < 0.6 else 1.0)
        left.append((x - dy / ln * width / 2, y + dx / ln * width / 2))
        right.append((x + dy / ln * width / 2, y - dx / ln * width / 2))
    d.polygon(left + right[::-1], fill=BLACK)
    r = w * 0.5 * H
    hx, hy = hand
    ex, ey = c[-3]
    ang = math.atan2(hy - ey, hx - ex)
    hw, hh = w * 0.62 * H, w * 0.5 * H
    pts = []
    for k in range(16):
        t = math.tau * k / 16
        px, py = math.cos(t) * hw, math.sin(t) * hh
        pts.append((hx + px * math.cos(ang) - py * math.sin(ang) + math.cos(ang) * hw * 0.4, hy + px * math.sin(ang) + py * math.cos(ang) + math.sin(ang) * hw * 0.4))
    d.polygon(pts, fill=BLACK)


def merge(base, layer, glow):
    """Put `layer` on `base` with a thin light edge so overlapping bodies stay readable."""
    alpha = layer.getchannel("A")
    halo = alpha.filter(ImageFilter.MaxFilter(7))
    edge = ImageChops.subtract(halo, alpha).point(lambda v: min(255, v * 2))
    rim = Image.new("RGBA", base.size, tuple(glow[:3]) + (255,))
    rim.putalpha(edge)
    base.alpha_composite(rim)
    base.alpha_composite(layer)


class Fig:
    """One person placed in the picture; P() gives pixel positions after leaning."""

    def __init__(self, kind, ox, feet, H, mirror=False, deg=0.0, pivot=None, **kw):
        self.kind, self.ox, self.feet, self.H, self.mirror, self.deg = kind, ox, feet, H, mirror, deg
        self.pivot = pivot or (ox, feet)
        self.kw = kw

    def P(self, fx, fy):
        return rot(at((fx, fy), self.ox, self.feet, self.H, self.mirror), self.pivot, self.deg)

    def layer(self, size):
        base = boy(size, self.ox, self.feet, self.H, self.mirror, **self.kw) if self.kind == "boy" else girl(size, self.ox, self.feet, self.H, self.mirror, **self.kw)
        return turn(base, self.deg, self.pivot)
