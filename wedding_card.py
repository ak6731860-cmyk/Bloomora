"""The Royal Wedding card: a limited-edition, black-and-gold wedding invitation.

A glowing mandala halo behind the couple, a gold mandap arch, hanging marigold
and pearl strings, roses, diyas and a numbered plaque, with both names on a
matching panel. Everything is drawn with Pillow.
"""

import io
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import cards
import silhouette
from cards import CARD_SIZE, _chrome, _flare, _font, _glass_panel, _gradient_text, _name_font, _radial, _vignette

GOLD = (236, 190, 104)
STOPS = ((255, 244, 214), (246, 206, 120), (190, 130, 40))


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _rose(d, cx, cy, r, base=(168, 18, 44)):
    """A layered rose: dark outer petals to a bright heart, with a gold rim."""
    for i in range(9):
        t = i / 8
        rr = r * (1 - t * 0.82)
        off = r * 0.05 * i
        col = _lerp(_lerp(base, (60, 0, 14), 0.5), _lerp(base, (255, 120, 140), 0.55), t)
        d.ellipse([cx - rr + off * math.cos(i * 1.9), cy - rr + off * math.sin(i * 1.9), cx + rr + off * math.cos(i * 1.9), cy + rr + off * math.sin(i * 1.9)],
                  fill=col + (255,), outline=_lerp(base, (20, 0, 4), 0.6) + (255,), width=2)
    for k in range(3):
        d.arc([cx - r * 0.5 + k * 6, cy - r * 0.5 + k * 6, cx + r * 0.4, cy + r * 0.4], 200 + k * 40, 330 + k * 30, fill=(255, 200, 190, 210), width=3)


def _cluster(d, cx, cy, size, flip=1, rng=None):
    rng = rng or random.Random(1)
    for k in range(5):  # leaves behind
        ang = math.radians(-70 + k * 40) * flip + (0 if flip > 0 else math.pi)
        cards._leaf(d, cx + math.cos(ang) * size * 0.9, cy + math.sin(ang) * size * 0.9, ang, (214, 168, 88), int(size * 1.1), int(size * 0.4), 1.0)
    _rose(d, cx, cy, size)
    _rose(d, cx + flip * size * 1.05, cy + size * 0.55, size * 0.62, (196, 30, 58))
    _rose(d, cx - flip * size * 0.15, cy + size * 1.15, size * 0.5, (140, 12, 36))


def _halo(canvas, cx, cy, r):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k in range(60, 0, -1):  # glowing disc
        t = k / 60
        rr = r * t
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=_lerp((255, 236, 176), (186, 98, 28), t ** 0.8) + (255,))
    for rr, a in ((r + 22, 200), (r + 46, 130), (r + 84, 80), (r + 130, 50)):  # mandala rings
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=GOLD + (a,), width=2)
    for k in range(36):  # lotus petals around the disc
        ang = math.tau * k / 36
        cards._leaf(d, cx + math.cos(ang) * (r + 62), cy + math.sin(ang) * (r + 62), ang, GOLD, 52, 18, 0.8)
    for k in range(72):
        ang = math.tau * (k + 0.5) / 72
        x, y = cx + math.cos(ang) * (r + 106), cy + math.sin(ang) * (r + 106)
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 240, 200, 200))
    glow = layer.filter(ImageFilter.GaussianBlur(28))
    canvas.paste(Image.alpha_composite(canvas.convert("RGBA"), glow).convert("RGB"))
    canvas.paste(Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB"))


def _arch(d, size):
    w, h = size
    cx = w // 2
    pts = [(cx - 470, 1030), (cx - 470, 640), (cx - 400, 360), (cx - 220, 190), (cx, 126), (cx + 220, 190), (cx + 400, 360), (cx + 470, 640), (cx + 470, 1030)]
    from couple_cards import spline_open
    curve = spline_open(pts)
    for off, wd, a in ((0, 8, 255), (16, 3, 150), (30, 2, 90)):
        d.line([(x, y + off) for x, y in curve], fill=GOLD + (a,), width=wd, joint="curve")
    # pearls along the arch
    for i in range(0, len(curve), 5):
        x, y = curve[i]
        d.ellipse([x - 7, y + 40 - 7, x + 7, y + 40 + 7], fill=(255, 248, 232, 230), outline=(190, 150, 80, 255))


def _garlands(d, rng, size):
    w, h = size
    for x0, x1, y0, sag in ((110, 340, 200, 70), (740, 970, 200, 70)):
        for t in range(12):
            u = t / 11
            x = x0 + (x1 - x0) * u
            y = y0 + math.sin(u * math.pi) * sag
            r = rng.randint(15, 20)
            col = [(255, 150, 30), (255, 196, 50), (250, 100, 60), (255, 220, 90)][t % 4]
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,), outline=(150, 70, 10, 255), width=3)
    for x in (160, 920):  # hanging strings
        for j in range(8):
            r = 11
            y = 120 + j * 30 + (abs(x - 540) / 540) * 10
            d.ellipse([x - r, y - r, x + r, y + r], fill=((255, 170, 40), (255, 214, 90))[j % 2] + (235,))


def _diyas(canvas, size):
    w, h = size
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(canvas)
    xs = [180, 300, 420, 540, 660, 780, 900]
    for x in xs:
        gd.ellipse([x - 44, 1010 - 44, x + 44, 1010 + 44], fill=(255, 190, 90, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(20))
    canvas.paste(Image.alpha_composite(canvas.convert("RGBA"), glow).convert("RGB"))
    d = ImageDraw.Draw(canvas)
    for x in xs:
        d.pieslice([x - 26, 1000, x + 26, 1034], 0, 180, fill=(206, 118, 40), outline=(255, 214, 120), width=2)
        d.ellipse([x - 5, 972, x + 5, 1004], fill=(255, 226, 130))


def render_wedding_card(first, second, couple_names, initials, date=None):
    first = cards.clean_card_name(first) or "Aria"
    second = cards.clean_card_name(second) or "Kabir"
    width, height = CARD_SIZE
    seed = sum(map(ord, first + second))
    rng = random.Random(seed)
    canvas = _radial(CARD_SIZE, (92, 8, 28), (8, 0, 5))
    cards._rays(canvas, width // 2, 600, (255, 190, 100), 24, 9)
    _halo(canvas, width // 2, 600, 300)
    layer = Image.new("RGBA", CARD_SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    _arch(d, CARD_SIZE)
    _garlands(d, rng, CARD_SIZE)
    # frame: double gold border, corner filigree
    d.rounded_rectangle([22, 22, width - 22, height - 22], radius=44, outline=GOLD + (255,), width=5)
    d.rounded_rectangle([40, 40, width - 40, height - 40], radius=32, outline=GOLD + (150,), width=2)
    cards._filigree(d, width, height, GOLD)
    cards._corners(d, CARD_SIZE, 58, GOLD)
    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    cards._bokeh(canvas, (255, 190, 110), seed)

    # the couple, big, standing in the halo
    pose = silhouette.dance((2160, 1280), (255, 226, 160), 1080, garland=True)
    pose = pose.resize((1404, 832), Image.LANCZOS)
    cl = Image.new("RGBA", CARD_SIZE, (0, 0, 0, 0))
    cl.paste(pose, (width // 2 - 702 - 6, 1030 - 740), pose)
    shadow = Image.new("L", CARD_SIZE, 0)
    ImageDraw.Draw(shadow).ellipse([width // 2 - 360, 1010, width // 2 + 360, 1050], fill=170)
    canvas.paste(Image.new("RGB", CARD_SIZE, (0, 0, 0)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(16)))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), cl).convert("RGB")

    # flowers and diyas
    layer = Image.new("RGBA", CARD_SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    _cluster(d, 86, 980, 48, 1, rng)
    _cluster(d, width - 86, 980, 48, -1, rng)
    _cluster(d, 100, 150, 42, 1, rng)
    _cluster(d, width - 100, 150, 42, -1, rng)
    canvas = Image.alpha_composite(canvas.convert("RGB").convert("RGBA"), layer).convert("RGB")
    _diyas(canvas, CARD_SIZE)

    # numbered plaque and title
    ov = Image.new("RGBA", CARD_SIZE, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([690, 52, 1030, 124], radius=30, fill=(10, 2, 6, 220), outline=GOLD + (255,), width=3)
    f1, f2 = _font("Crimson-SemiBold.ttf", 34) if False else _font("Poppins-Medium.ttf", 28), _font("Poppins-Light.ttf", 15)
    od.text((860 - od.textlength("No. %03d / 999" % (seed % 999 + 1), font=f1) / 2, 62), "No. %03d / 999" % (seed % 999 + 1), font=f1, fill=(255, 236, 190, 255))
    t = "ROYAL WEDDING EDITION"
    od.text((860 - od.textlength(t, font=f2) / 2, 98), t, font=f2, fill=GOLD + (255,))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), ov).convert("RGB")
    title_font = _name_font("Shubh Vivah", 92)
    _gradient_text(canvas, ["Shubh Vivah"], title_font, (width // 2, 250), _chrome(STOPS), 0)

    # names panel
    shade = Image.new("L", CARD_SIZE, 0)
    sd = ImageDraw.Draw(shade)
    for y in range(980, height):
        sd.line([(0, y), (width, y)], fill=int(200 * ((y - 980) / (height - 980)) ** 1.3))
    canvas.paste(Image.new("RGB", CARD_SIZE, (0, 0, 0)), (0, 0), shade)
    canvas = canvas.convert("RGBA")
    _glass_panel(canvas, [110, 1066, width - 110, 1262], GOLD)
    spec = {"dim": (230, 186, 120), "line": GOLD}
    couple_names(canvas, first, second, 1140, STOPS, 840)
    initials(canvas, first, second, 1226, spec)
    dd = ImageDraw.Draw(canvas)
    sub = (date or "TOGETHER WITH THEIR FAMILIES").upper()
    sf = _font("Poppins-Light.ttf", 21)
    dd.text(((width - dd.textlength(sub, font=sf)) / 2, 1288), sub, font=sf, fill=spec["dim"] + (255,))
    _flare(canvas, 150, 1090, 36, (255, 244, 214))
    canvas = canvas.convert("RGB")
    _vignette(canvas, 0.35)
    out = io.BytesIO()
    canvas.save(out, "PNG", optimize=True)
    return out.getvalue()
