"""Illustrated love cards: a framed silhouette-couple picture in four colourways.

The pictures are in assets/art/ (moon, rain, sit, heart). Each card is recoloured
(gold, silver, emerald, rose) and gets a plaque with both names. Replace the
jpg files to use your own art; keep the same names.
"""

import io
import os

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from cards import CARD_SIZE, _chrome, _glass_panel, _flare

ART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "art")


def _hue(img, deg):
    h, s, v = img.convert("HSV").split()
    shift = int(round(deg / 360 * 256))
    h = h.point(lambda x: (x + shift) % 256)
    return Image.merge("HSV", (h, s, v)).convert("RGB")


def _gold(img):
    return img


def _silver(img):
    gray = ImageOps.autocontrast(img.convert("L"), cutoff=1)
    return ImageOps.colorize(gray, (4, 6, 10), (248, 250, 255), mid=(138, 150, 168))


def _emerald(img):
    out = _hue(img, 108)
    out = ImageEnhance.Color(out).enhance(0.8)
    return ImageEnhance.Brightness(out).enhance(1.08)


def _rose(img):
    out = _hue(img, -38)
    out = ImageEnhance.Brightness(out).enhance(1.65)
    out = ImageEnhance.Color(out).enhance(0.72)
    pale = Image.new("RGB", out.size, (255, 208, 224))
    return ImageChops.screen(out, Image.eval(pale, lambda v: int(v * 0.3)))


ART = {
    "gold": {"label": "🌕 Golden Moon", "file": "moon", "fn": _gold, "tag": "U N D E R   A   G O L D E N   M O O N",
             "text": ((255, 242, 208), (242, 198, 122), (176, 120, 50)), "line": (226, 180, 100), "dim": (222, 184, 128)},
    "silver": {"label": "🌧 Silver Rain", "file": "rain", "fn": _silver, "tag": "L O V E   I N   T H E   R A I N",
               "text": ((255, 255, 255), (216, 224, 238), (140, 152, 176)), "line": (204, 214, 230), "dim": (176, 188, 208)},
    "emerald": {"label": "🌿 Emerald Night", "file": "sit", "fn": _emerald, "tag": "T W O   S O U L S ,   O N E   N I G H T",
                "text": ((232, 255, 238), (150, 224, 176), (56, 142, 98)), "line": (120, 214, 160), "dim": (150, 206, 176)},
    "rose": {"label": "🌸 Rose Heart", "file": "heart", "fn": _rose, "tag": "T W O   H E A R T S ,   O N E   S T O R Y",
             "text": ((255, 244, 247), (248, 200, 216), (206, 128, 158)), "line": (240, 176, 200), "dim": (232, 186, 204)},
}

_base_cache: dict = {}


def _base(key):
    if key not in _base_cache:
        spec = ART[key]
        art = Image.open(os.path.join(ART_DIR, spec["file"] + ".jpg")).convert("RGB")
        art = spec["fn"](art).resize(CARD_SIZE, Image.LANCZOS)
        _base_cache[key] = art.filter(ImageFilter.UnsharpMask(radius=2, percent=55, threshold=2))
    return _base_cache[key].copy()


def render_art_card(first, second, key, couple_names, initials, subline=None):
    """couple_names / initials come from couple_cards (same matching name panel)."""
    spec = ART[key]
    canvas = _base(key)
    width, height = canvas.size
    # a soft dark base under the plaque so the names are always readable
    shade = Image.new("L", canvas.size, 0)
    sd = ImageDraw.Draw(shade)
    for y in range(900, height):
        sd.line([(0, y), (width, y)], fill=int(190 * ((y - 900) / (height - 900)) ** 1.4))
    canvas.paste(Image.new("RGB", canvas.size, (0, 0, 0)), (0, 0), shade)
    canvas = canvas.convert("RGBA")
    _glass_panel(canvas, [120, 1040, width - 120, 1250], spec["line"])
    couple_names(canvas, first, second, 1118, spec["text"], 820)
    initials(canvas, first, second, 1218, spec)
    d = ImageDraw.Draw(canvas)
    from cards import _font
    f = _font("Poppins-Light.ttf", 20)
    tag = subline or spec["tag"]
    d.text(((width - d.textlength(tag, font=f)) / 2, 1270), tag, font=f, fill=spec["dim"] + (255,))
    _flare(canvas, 160, 1070, 34, spec["text"][0])
    out = io.BytesIO()
    canvas.convert("RGB").save(out, "PNG", optimize=True)
    return out.getvalue()
