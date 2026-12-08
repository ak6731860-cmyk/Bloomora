"""Smooth full-body silhouette figures (boy and girl), used by silhouette.py."""

import math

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

