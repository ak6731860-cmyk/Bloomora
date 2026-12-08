"""Romantic couple poses (profile silhouettes from people.py)."""

import math
import random

from PIL import Image, ImageDraw

import people as pe
from people import Fig, limb, merge


def flat(base, layer, glow):
    base.alpha_composite(layer)

H = 960
FEET = 1135


def _mid(a, b, dy=0.0, dx=0.0):
    return ((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy)


def embrace(size, glow, cx=1080):
    """Foreheads together: his arms round her waist, hers round his neck."""
    b = Fig("boy", cx - 205, FEET, H, False, 7)
    g = Fig("girl", cx + 205, FEET - 52, H * 0.93, True, -8)
    base = Image.new("RGBA", size, (0, 0, 0, 0))
    base.alpha_composite(b.layer(size))
    merge(base, g.layer(size), glow)
    arms = Image.new("RGBA", size, (0, 0, 0, 0))
    waist = g.P(-0.06, 0.34)
    limb(arms, b.P(-0.02, 0.2), _mid(b.P(0.0, 0.2), waist, 0.1 * H, 0.1 * H), waist, H)
    nape = b.P(-0.06, 0.19)
    limb(arms, g.P(0.0, 0.2), _mid(g.P(0.0, 0.2), nape, 0.0, -0.02 * H), nape, H * 0.93)
    flat(base, arms, glow)
    return base


def backhug(size, glow, cx=1080):
    """He holds her from behind, chin on her shoulder; her hands rest on his arms."""
    b = Fig("boy", cx - 150, FEET, H, False, 9)
    g = Fig("girl", cx + 120, FEET - 8, H * 0.92, False, -5)
    base = Image.new("RGBA", size, (0, 0, 0, 0))
    base.alpha_composite(b.layer(size))
    merge(base, g.layer(size), glow)
    arms = Image.new("RGBA", size, (0, 0, 0, 0))
    front = g.P(0.09, 0.36)
    limb(arms, b.P(0.0, 0.2), _mid(b.P(0.0, 0.2), front, 0.1 * H, 0.06 * H), front, H)
    limb(arms, g.P(0.0, 0.21), _mid(g.P(0.0, 0.21), front, 0.02 * H, 0.12 * H), (front[0] - 25, front[1] - 10), H * 0.92)
    flat(base, arms, glow)
    return base


def dip(size, glow, cx=1080):
    """A dramatic dip: he bends over her, she arches back with an arm round his neck."""
    b = Fig("boy", cx - 200, FEET, H, False, 12)
    gh = H * 0.93
    g = Fig("girl", cx + 190, FEET, gh, True, 27, pivot=(cx + 190, FEET - 0.42 * gh))
    base = Image.new("RGBA", size, (0, 0, 0, 0))
    base.alpha_composite(b.layer(size))
    merge(base, g.layer(size), glow)
    arms = Image.new("RGBA", size, (0, 0, 0, 0))
    back = g.P(-0.06, 0.36)
    limb(arms, b.P(0.0, 0.21), _mid(b.P(0.0, 0.21), back, 0.1 * H, 0.04 * H), (back[0] + 10, back[1] + 24), H)
    nape = b.P(-0.06, 0.19)
    limb(arms, g.P(0.0, 0.21), _mid(g.P(0.0, 0.21), nape, 0.0, 0.03 * H), nape, gh)
    sh = g.P(0.02, 0.21)
    limb(arms, sh, (sh[0] + 0.1 * H, sh[1] - 0.1 * H), (sh[0] + 0.2 * H, sh[1] - 0.22 * H), gh)
    flat(base, arms, glow)
    return base


def dance(size, glow, cx=1080, garland=False):
    """A slow dance: joined hands raised, his hand on her waist, her gown swirling."""
    b = Fig("boy", cx - 190, FEET, H, False, 3)
    g = Fig("girl", cx + 190, FEET, H * 0.93, True, -3)
    base = Image.new("RGBA", size, (0, 0, 0, 0))
    base.alpha_composite(b.layer(size))
    merge(base, g.layer(size), glow)
    arms = Image.new("RGBA", size, (0, 0, 0, 0))
    top = (cx + 5, FEET - 0.93 * H)
    limb(arms, b.P(0.03, 0.22), (cx - 150, FEET - 0.7 * H), top, H)
    limb(arms, g.P(0.0, 0.22), (cx + 150, FEET - 0.72 * H), top, H * 0.93)
    waist = g.P(-0.06, 0.34)
    limb(arms, b.P(-0.02, 0.21), (b.P(0.0, 0.3)[0] + 0.12 * H, b.P(0.0, 0.3)[1] + 0.02 * H), waist, H)
    sh = g.P(0.04, 0.22)
    limb(arms, sh, (sh[0] + 0.1 * H, sh[1] + 0.13 * H), (sh[0] + 0.2 * H, sh[1] + 0.22 * H), H * 0.93)
    flat(base, arms, glow)
    if garland:  # a marigold varmala drooping between their necks
        rng = random.Random(3)
        a, c = b.P(0.06, 0.17), g.P(0.04, 0.17)
        d = ImageDraw.Draw(base)
        for t in range(26):
            u = t / 25
            x = a[0] + (c[0] - a[0]) * u
            y = a[1] + (c[1] - a[1]) * u + math.sin(u * math.pi) * 0.2 * H
            r = rng.randint(15, 20)
            col = [(255, 150, 30), (255, 196, 50), (246, 90, 110)][t % 3]
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,), outline=(150, 70, 10, 255), width=3)
    return base


POSES = {"embrace": embrace, "backhug": backhug, "dip": dip, "dance": dance}
BASE = FEET
