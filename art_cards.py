"""Love cards (4 colours) and wedding invitations (2) from illustrated art.

The pictures live in assets/art/ (love-*.png, wed-*.png). The sample names
printed in the art are painted over and the person's own names are written in
the same style: a thin script in the card's colour. To get the exact calligraphy
of the art, copy a script font (for example Great Vibes or Allura, both free)
into fonts/ as Script.ttf and the bot will use it for Latin names.
"""

import io
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import cards
from cards import _font, clean_card_name

ART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "art")

# box = area to paint over (x0, y0, x1, y1), all in the art's own pixels
LOVE = {
    "gold": {"label": "🌕 Golden Destiny", "box": (55, 650, 305, 792), "center": (178, 722), "w": 238, "h": 124, "stagger": 16,
             "top": (252, 230, 182), "bottom": (214, 164, 96), "glow": (255, 190, 100)},
    "purple": {"label": "🔮 Violet Forever", "box": (26, 650, 258, 792), "center": (140, 722), "w": 214, "h": 124, "stagger": 16,
               "top": (238, 196, 255), "bottom": (178, 112, 216), "glow": (190, 110, 255)},
    "red": {"label": "🌧 Ruby Rain", "box": (88, 764, 262, 846), "center": (176, 806), "w": 164, "h": 72, "stagger": 12,
            "top": (255, 182, 174), "bottom": (216, 86, 94), "glow": (255, 70, 70)},
    "blue": {"label": "🌙 Sapphire Moon", "box": (32, 652, 272, 768), "center": (152, 710), "w": 226, "h": 108, "stagger": 16,
             "top": (236, 244, 255), "bottom": (150, 184, 242), "glow": (110, 160, 255)},
}
WEDDING = {
    "gold": {"label": "👑 Golden Crown", "box": (140, 672, 668, 780), "center": (402, 728), "w": 500, "h": 84,
             "top": (255, 236, 190), "bottom": (214, 160, 90), "glow": (255, 190, 100),
             "date_box": (262, 790, 552, 826), "date_center": (408, 808)},
    "purple": {"label": "💜 Violet Royal", "box": (182, 712, 612, 800), "center": (398, 757), "w": 410, "h": 78,
               "top": (250, 226, 255), "bottom": (196, 140, 232), "glow": (190, 110, 255),
               "date_box": (276, 826, 524, 864), "date_center": (400, 845)},
}
LOVE_SCALE, WED_SCALE = 2.0, 1.5

_cache: dict = {}


def _art(kind, key):
    name = f"{kind}-{key}"
    if name not in _cache:
        _cache[name] = Image.open(os.path.join(ART_DIR, name + ".png")).convert("RGB")
    return _cache[name].copy()


def _script(text, size):
    custom = os.path.join(cards.FONT_DIR, "Script.ttf")
    if os.path.exists(custom) and all(ord(ch) <= 0x24F for ch in text):
        from PIL import ImageFont
        try:
            return ImageFont.truetype(custom, int(size * 1.15))
        except OSError:
            pass
    if any(ord(ch) > 0x24F for ch in text):
        return _font("FreeSerif.ttf", size)
    return _font("CrimsonText-Italic.ttf", size)


def _patch(img, box):
    """Paint a box with the surrounding dark colour, feathered, so old text disappears."""
    x0, y0, x1, y1 = box
    strips = [img.crop((x0, y0 - 6, x1, y0 - 2)), img.crop((x0, y1 + 2, x1, y1 + 6)), img.crop((x0 - 6, y0, x0 - 2, y1)), img.crop((x1 + 2, y0, x1 + 6, y1))]
    px = [p for s in strips for p in s.resize((1, 1), Image.BOX).getdata()]
    col = tuple(int(sum(p[i] for p in px) / len(px) * 0.8) for i in range(3))
    grow_x, grow_y = int((x1 - x0) * 0.03) + 6, int((y1 - y0) * 0.04) + 3
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rectangle([x0 - grow_x, y0 - grow_y, x1 + grow_x, y1 + grow_y], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(max(6, (y1 - y0) // 8)))
    mask = mask.point(lambda v: min(255, int(v * 1.5)))
    img.paste(Image.new("RGB", img.size, col), (0, 0), mask)


def _heart(d, cx, cy, size, color, width):
    pts = []
    for k in range(60):
        t = math.tau * k / 60
        pts.append((cx + 16 * math.sin(t) ** 3 * size / 17, cy - (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * size / 17))
    d.line(pts + [pts[0]], fill=color, width=width, joint="curve")


def _draw_text(img, lines, spec, scale, heart=False):
    """Write one or two names in the card's colours with a soft glow."""
    cx, cy = spec["center"][0] * scale, spec["center"][1] * scale
    max_w, max_h = spec["w"] * scale, spec["h"] * scale
    probe = ImageDraw.Draw(Image.new("L", (10, 10)))
    stagger = spec.get("stagger", 0) * scale
    size = int(max_h * (1.35 if heart else 0.62))
    while size > 24:
        fonts = [_script(t, size) for t in lines]
        widths = [probe.textlength(t, font=f) for t, f in zip(lines, fonts)]
        gap = size * 1.3 if heart else 0
        total_w = sum(widths) + gap * (len(lines) - 1) if heart else max(widths) + (stagger * 2 if len(lines) > 1 else 0)
        heights = [f.getbbox(t)[3] - f.getbbox(t)[1] for t, f in zip(lines, fonts)]
        total_h = max(heights) if heart else sum(heights) + size * 0.12 * (len(lines) - 1)
        if total_w <= max_w and total_h <= max_h:
            break
        size -= 4
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    hl = Image.new("L", img.size, 0)
    hd = ImageDraw.Draw(hl)
    if heart:
        x = cx - total_w / 2
        for i, (t, f, w) in enumerate(zip(lines, fonts, widths)):
            md.text((x, cy), t, font=f, fill=255, anchor="lm")
            x += w
            if i == 0:
                _heart(hd, x + gap / 2, cy - size * 0.02, size * 0.5, 255, max(3, int(size * 0.045)))
                x += gap
        mask.paste(hl, (0, 0), hl)
    else:
        y = cy - total_h / 2
        for i, (t, f, h) in enumerate(zip(lines, fonts, heights)):
            off = (-stagger if i == 0 else stagger) if len(lines) > 1 else 0
            md.text((cx + off, y + h / 2), t, font=f, fill=255, anchor="mm")
            y += h + size * 0.12
    bbox = mask.getbbox() or (0, 0, img.width, img.height)
    grad = Image.new("RGB", img.size)
    gd = ImageDraw.Draw(grad)
    h = max(1, bbox[3] - bbox[1])
    for yy in range(bbox[1] - 2, bbox[3] + 3):
        t = min(1, max(0, (yy - bbox[1]) / h))
        gd.line([(0, yy), (img.width, yy)], fill=tuple(int(spec["top"][i] + (spec["bottom"][i] - spec["top"][i]) * t) for i in range(3)))
    glow = mask.filter(ImageFilter.GaussianBlur(max(6, size * 0.14))).point(lambda v: int(v * 0.8))
    img.paste(Image.new("RGB", img.size, spec["glow"]), (0, 0), glow)
    img.paste(grad, (0, 0), mask)
    return img


def _finish(img):
    out = io.BytesIO()
    img.save(out, "JPEG", quality=94, subsampling=0, optimize=True)
    return out.getvalue()


def _prepare(kind, key, scale, box):
    img = _art(kind, key)
    img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=50, threshold=2))
    return img, tuple(int(v * scale) for v in box)


def _names(first, second):
    return clean_card_name(first) or "Aria", clean_card_name(second) or "Kabir"


def render_love_card(first, second, key):
    spec = LOVE[key]
    first, second = _names(first, second)
    img, box = _prepare("love", key, LOVE_SCALE, spec["box"])
    _patch(img, box)
    _draw_text(img, [first, second], spec, LOVE_SCALE)
    return _finish(img)


def render_wedding_card(first, second, key, date=None):
    spec = WEDDING[key]
    first, second = _names(first, second)
    img, box = _prepare("wed", key, WED_SCALE, spec["box"])
    _patch(img, box)
    _draw_text(img, [first, second], spec, WED_SCALE, heart=True)
    if date:
        _patch(img, tuple(int(v * WED_SCALE) for v in spec["date_box"]))
        f = _font("Poppins-Light.ttf", int(22 * WED_SCALE))
        text = "   ".join(" ".join(date.upper()).split("   ")) if False else "  ".join(date.upper())
        d = ImageDraw.Draw(img)
        cx, cy = spec["date_center"][0] * WED_SCALE, spec["date_center"][1] * WED_SCALE
        while d.textlength(text, font=f) > (spec["date_box"][2] - spec["date_box"][0]) * WED_SCALE and f.size > 16:
            f = _font("Poppins-Light.ttf", f.size - 2)
        d.text((cx, cy), text, font=f, fill=spec["top"], anchor="mm")
    return _finish(img)


def _collage(title, items, thumb, cols):
    pad, head = 22, 100
    rows = (len(items) + cols - 1) // cols
    width = cols * thumb[0] + (cols + 1) * pad
    height = head + rows * (thumb[1] + 64) + pad
    sheet = cards._radial((width, height), (40, 22, 40), (8, 6, 12))
    d = ImageDraw.Draw(sheet)
    tf, lf = _font("Poppins-Medium.ttf", 32), _font("Poppins-Light.ttf", 24)
    d.text(((width - d.textlength(title, font=tf)) / 2, 34), title, font=tf, fill=(236, 196, 150))
    for i, (label, data) in enumerate(items):
        x, y = pad + (i % cols) * (thumb[0] + pad), head + (i // cols) * (thumb[1] + 64)
        im = Image.open(io.BytesIO(data)).convert("RGB").resize(thumb, Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x - 1, y - 1, x + thumb[0], y + thumb[1]], outline=(236, 196, 150), width=1)
        t = f"{i + 1}  {label}"
        d.text((x + (thumb[0] - d.textlength(t, font=lf)) / 2, y + thumb[1] + 16), t, font=lf, fill=(236, 196, 150))
    out = io.BytesIO()
    sheet.save(out, "JPEG", quality=88)
    return out.getvalue()


def love_collage(first, second):
    items = [(k.upper(), render_love_card(first, second, k)) for k in LOVE]
    return _collage("C H O O S E   Y O U R   L O V E   C A R D", items, (270, 768), 4)


def wedding_collage(first, second, date=None):
    items = [(k.upper(), render_wedding_card(first, second, k, date)) for k in WEDDING]
    return _collage("C H O O S E   Y O U R   W E D D I N G   C A R D", items, (450, 600), 2)
