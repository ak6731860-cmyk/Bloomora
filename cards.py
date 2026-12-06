"""Premium name cards and the welcome banner, drawn with Pillow."""

import io
import math
import os
import random
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE, "fonts")
ASSET_DIR = os.path.join(BASE, "assets")

CARD_SIZE = (1080, 1350)
BANNER_SIZE = (1280, 720)

STYLES = {
    "gold": {
        "label": "🖤 Gold Noir",
        "bg": ((26, 20, 12), (6, 6, 8)),
        "text": ((250, 232, 170), (212, 170, 80), (146, 104, 34)),
        "line": (201, 162, 74),
        "dim": (150, 124, 70),
        "look": "laurel", "tag": "S I G N A T U R E   N A M E", "rays": True,
    },
    "rose": {
        "label": "🌸 Rose Pearl",
        "bg": ((252, 243, 238), (240, 212, 208)),
        "text": ((238, 176, 154), (183, 110, 121), (128, 66, 80)),
        "line": (183, 110, 121),
        "dim": (170, 120, 125),
        "look": "floral", "tag": "R O S E   A T E L I E R", "rays": False,
    },
    "emerald": {
        "label": "💚 Emerald Gold",
        "bg": ((16, 58, 46), (4, 18, 16)),
        "text": ((255, 240, 190), (226, 190, 100), (160, 120, 40)),
        "line": (214, 178, 92),
        "dim": (170, 150, 90),
        "look": "deco", "tag": "E M E R A L D   E D I T I O N", "rays": True,
    },
    "ruby": {
        "label": "❤️ Ruby Velvet",
        "bg": ((96, 14, 34), (22, 4, 10)),
        "text": ((255, 236, 200), (240, 196, 120), (176, 120, 50)),
        "line": (226, 180, 100),
        "dim": (196, 150, 110),
        "look": "baroque", "tag": "R U B Y   R E S E R V E", "rays": True,
    },
    "platinum": {
        "label": "🤍 Platinum Navy",
        "bg": ((24, 38, 74), (6, 10, 24)),
        "text": ((255, 255, 255), (214, 224, 242), (150, 166, 200)),
        "line": (196, 208, 232),
        "dim": (140, 156, 190),
        "look": "geometry", "tag": "P L A T I N U M   C L U B", "rays": False,
    },
    "violet": {
        "label": "🔮 Midnight Violet",
        "bg": ((70, 36, 120), (16, 10, 40)),
        "text": ((255, 255, 255), (208, 190, 255), (150, 124, 232)),
        "line": (190, 170, 245),
        "dim": (140, 120, 200),
        "look": "celestial", "tag": "M I D N I G H T   M U S E", "rays": False,
    },
    "onyx": {
        "label": "🖤 Onyx Silver",
        "bg": ((40, 40, 44), (4, 4, 6)),
        "text": ((255, 255, 255), (206, 208, 216), (128, 132, 148)),
        "line": (190, 192, 204),
        "dim": (130, 132, 146),
        "look": "monogram", "tag": "O N Y X   C O L L E C T I O N", "rays": False,
    },
}


_SYSTEM_FONTS = [
    # Windows
    r"C:\Windows\Fonts\georgiai.ttf", r"C:\Windows\Fonts\timesi.ttf",
    r"C:\Windows\Fonts\times.ttf", r"C:\Windows\Fonts\arial.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
    "/Library/Fonts/Arial.ttf",
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
]

_font_warning_shown = False


def _font(file: str, size: int) -> ImageFont.ImageFont:
    """Bundled font first; if the fonts/ folder is missing, fall back safely."""
    global _font_warning_shown
    try:
        return ImageFont.truetype(os.path.join(FONT_DIR, file), size)
    except OSError:
        if not _font_warning_shown:
            _font_warning_shown = True
            print(
                f"[Bloomora] Font '{file}' not found in {FONT_DIR}. Copy the whole "
                "'fonts' folder next to bot.py for the best-looking cards."
            )
    for path in _SYSTEM_FONTS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)  # Pillow 10.1+
    except TypeError:
        return ImageFont.load_default()


def _name_font(text: str, size: int) -> ImageFont.ImageFont:
    if any(ord(ch) > 0x24F for ch in text):  # Devanagari etc.
        return _font("FreeSerif.ttf", size)
    return _font("CrimsonText-SemiBoldItalic.ttf", size)


def self_check() -> tuple[bool, str]:
    """Try to draw a card; return (ok, reason). Used at bot start-up."""
    try:
        render_card("Bloomora", "gold")
    except Exception as error:  # noqa: BLE001 - we want the reason, whatever it is
        return False, f"{type(error).__name__}: {error}"
    missing = [
        name
        for name in ("CrimsonText-SemiBoldItalic.ttf", "Poppins-Medium.ttf", "Poppins-Light.ttf", "FreeSerif.ttf")
        if not os.path.exists(os.path.join(FONT_DIR, name))
    ]
    if missing:
        return True, f"works, but these fonts are missing from {FONT_DIR}: {', '.join(missing)}"
    return True, "ok"


def _radial(size, inner, outer) -> Image.Image:
    width, height = size
    small = Image.radial_gradient("L").resize((width, height))
    return Image.composite(
        Image.new("RGB", size, outer), Image.new("RGB", size, inner), small
    )


def _vertical_gradient(size, stops) -> Image.Image:
    width, height = size
    image = Image.new("RGB", size)
    pixels = image.load()
    last = len(stops) - 1
    for y in range(height):
        position = y / max(1, height - 1) * last
        index = min(int(position), last - 1)
        blend = position - index
        color = tuple(
            int(stops[index][c] * (1 - blend) + stops[index + 1][c] * blend)
            for c in range(3)
        )
        for x in range(width):
            pixels[x, y] = color
    return image


def _star(draw, cx, cy, radius, color):
    inner = radius * 0.28
    points = [
        (cx, cy - radius), (cx + inner, cy - inner), (cx + radius, cy),
        (cx + inner, cy + inner), (cx, cy + radius), (cx - inner, cy + inner),
        (cx - radius, cy), (cx - inner, cy - inner),
    ]
    draw.polygon(points, fill=color)


def _diamond(draw, cx, cy, radius, color):
    draw.polygon(
        [(cx, cy - radius), (cx + radius, cy), (cx, cy + radius), (cx - radius, cy)],
        fill=color,
    )


def _divider(draw, cx, y, half_width, color):
    draw.line([(cx - half_width, y), (cx - 26, y)], fill=color, width=3)
    draw.line([(cx + 26, y), (cx + half_width, y)], fill=color, width=3)
    _diamond(draw, cx, y, 12, color)
    _diamond(draw, cx - 44, y, 5, color)
    _diamond(draw, cx + 44, y, 5, color)


def _corners(draw, size, margin, color):
    width, height = size
    arm = 120
    for (x, y, dx, dy) in [
        (margin, margin, 1, 1), (width - margin, margin, -1, 1),
        (margin, height - margin, 1, -1), (width - margin, height - margin, -1, -1),
    ]:
        draw.line([(x, y), (x + dx * arm, y)], fill=color, width=5)
        draw.line([(x, y), (x, y + dy * arm)], fill=color, width=5)
        _diamond(draw, x + dx * 22, y + dy * 22, 9, color)


def _sparkles(draw, size, color, seed, keep_out):
    rng = random.Random(seed)
    width, height = size
    placed = 0
    while placed < 16:
        x, y = rng.randint(90, width - 90), rng.randint(90, height - 90)
        if any(r[0] < x < r[2] and r[1] < y < r[3] for r in keep_out):
            continue
        _star(draw, x, y, rng.choice([8, 11, 15, 20]), color + (150,))
        placed += 1



def _lattice(draw, size, color, step=46):
    """Very faint diagonal lattice, like engraved wallpaper."""
    w, h = size
    tone = color + (16,)
    for k in range(-h, w + h, step):
        draw.line([(k, 0), (k + h, h)], fill=tone, width=1)
        draw.line([(k, h), (k + h, 0)], fill=tone, width=1)


def _rosette(draw, cx, cy, radius, color):
    """Ring of petals + rings: the medallion that holds the initial."""
    for k in range(24):
        a = math.tau * k / 24
        px, py = cx + math.cos(a) * radius, cy + math.sin(a) * radius
        draw.ellipse([px - 9, py - 9, px + 9, py + 9], outline=color + (150,), width=2)
    draw.ellipse([cx - radius + 14, cy - radius + 14, cx + radius - 14, cy + radius - 14], outline=color + (255,), width=3)
    draw.ellipse([cx - radius + 26, cy - radius + 26, cx + radius - 26, cy + radius - 26], outline=color + (120,), width=1)


def _flourish(draw, cx, y, color, half=330):
    """Ornate rule: long line, small beads and a centre diamond."""
    draw.line([(cx - half, y), (cx - 34, y)], fill=color + (255,), width=2)
    draw.line([(cx + 34, y), (cx + half, y)], fill=color + (255,), width=2)
    draw.line([(cx - half + 40, y + 9), (cx - 60, y + 9)], fill=color + (120,), width=1)
    draw.line([(cx + 60, y + 9), (cx + half - 40, y + 9)], fill=color + (120,), width=1)
    _gem(draw, cx, y, 20, color)
    for dx in (-52, 52, -half, half):
        draw.ellipse([cx + dx - 4, y - 4, cx + dx + 4, y + 4], fill=color + (255,))


def _gem(draw, cx, cy, size, color):
    """A faceted brilliant-cut gem."""
    top, mid, bot = cy - size * 0.55, cy - size * 0.1, cy + size * 0.85
    crown = [(cx - size * 0.55, top), (cx + size * 0.55, top), (cx + size, mid), (cx - size, mid)]
    draw.polygon(crown, outline=color + (255,), fill=color + (120,))
    draw.polygon([(cx - size, mid), (cx + size, mid), (cx, bot)], outline=color + (255,), fill=color + (190,))
    draw.line([(cx - size * 0.3, mid), (cx - size * 0.55, top)], fill=color + (255,), width=1)
    draw.line([(cx + size * 0.3, mid), (cx + size * 0.55, top)], fill=color + (255,), width=1)
    draw.line([(cx - size * 0.3, mid), (cx, bot)], fill=color + (255,), width=1)
    draw.line([(cx + size * 0.3, mid), (cx, bot)], fill=color + (255,), width=1)


def _bokeh(canvas, color, seed):
    """Soft out-of-focus light discs, like a jeweller's window at night."""
    w, h = canvas.size
    rng = random.Random(seed)
    layer = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(layer)
    for _ in range(14):
        r = rng.randint(24, 70)
        x, y = rng.randint(0, w), rng.randint(0, h)
        d.ellipse([x - r, y - r, x + r, y + r], fill=rng.randint(10, 26))
    layer = layer.filter(ImageFilter.GaussianBlur(9))
    canvas.paste(Image.new("RGB", canvas.size, color), (0, 0), layer)


def _glass_panel(canvas, box, color):
    """Frosted plaque behind the name."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=34, fill=(255, 255, 255, 14), outline=color + (90,), width=2)
    d.rounded_rectangle([box[0] + 8, box[1] + 8, box[2] - 8, box[3] - 8], radius=28, outline=color + (40,), width=1)
    canvas.paste(Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB"))


def _flare(canvas, x, y, size, color):
    """A bright four-point lens flare."""
    layer = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(layer)
    d.ellipse([x - size * 0.12, y - size * 0.12, x + size * 0.12, y + size * 0.12], fill=255)
    d.line([(x - size, y), (x + size, y)], fill=200, width=3)
    d.line([(x, y - size), (x, y + size)], fill=200, width=3)
    d.line([(x - size * 0.5, y - size * 0.5), (x + size * 0.5, y + size * 0.5)], fill=90, width=2)
    d.line([(x - size * 0.5, y + size * 0.5), (x + size * 0.5, y - size * 0.5)], fill=90, width=2)
    glow = layer.filter(ImageFilter.GaussianBlur(size * 0.12))
    layer = ImageChops.lighter(layer.filter(ImageFilter.GaussianBlur(1)), glow)
    canvas.paste(Image.new("RGB", canvas.size, color), (0, 0), layer)


def _chrome(stops):
    """Gradient stops with a dark band in the middle: polished metal."""
    top, mid, low = stops
    return [top, mid, low, mid, top, mid, low]


def _vignette(canvas, strength=0.55):
    w, h = canvas.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse([-w * 0.25, -h * 0.2, w * 1.25, h * 1.2], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new("RGB", (w, h), (0, 0, 0))
    inverse = mask.point(lambda v: int((255 - v) * strength))
    canvas.paste(dark, (0, 0), inverse)


def _sheen(canvas, color):
    """Soft diagonal light band across the card."""
    w, h = canvas.size
    band = Image.new("L", (w, h), 0)
    ImageDraw.Draw(band).polygon([(w * 0.1, h), (w * 0.38, h), (w * 0.95, 0), (w * 0.67, 0)], fill=26)
    band = band.filter(ImageFilter.GaussianBlur(70))
    canvas.paste(Image.new("RGB", (w, h), color), (0, 0), band)


def _leaf(draw, x, y, angle, color, length=20, width=8, strength=1.0):
    pts = []
    for k in range(16):
        t = math.tau * k / 16
        lx, ly = math.cos(t) * length / 2, math.sin(t) * width / 2
        pts.append((x + lx * math.cos(angle) - ly * math.sin(angle),
                    y + lx * math.sin(angle) + ly * math.cos(angle)))
    draw.polygon(pts, outline=color + (int(230 * strength),), fill=color + (int(70 * strength),))


def _laurel(draw, cx, cy, radius, color):
    """Two leafy branches that wrap the medallion."""
    for side in (-1, 1):
        for k in range(10):
            a = math.radians(25 + 135 * k / 9)
            px, py = cx + side * radius * math.sin(a), cy + radius * math.cos(a)
            tangent = math.atan2(-radius * math.sin(a), side * radius * math.cos(a))
            _leaf(draw, px, py, tangent + 0.5 * side, color)
            _leaf(draw, px - side * 4, py - 3, tangent - 0.5 * side, color, 16, 6)


def _crown(draw, cx, cy, color):
    """Small three-point crown above the medallion."""
    pts = [(cx - 34, cy), (cx - 40, cy - 28), (cx - 18, cy - 12), (cx, cy - 38),
           (cx + 18, cy - 12), (cx + 40, cy - 28), (cx + 34, cy)]
    draw.polygon(pts, outline=color + (255,), fill=color + (60,))
    draw.line([(cx - 34, cy + 7), (cx + 34, cy + 7)], fill=color + (255,), width=3)
    for dx, dy in ((-40, -28), (0, -38), (40, -28)):
        draw.ellipse([cx + dx - 5, cy + dy - 5, cx + dx + 5, cy + dy + 5], fill=color + (255,))


def _filigree(draw, w, h, color):
    """Curled arcs tucked into the four corners."""
    inset = 110
    for (x, y, a0) in ((inset, inset, 180), (w - inset, inset, 270), (w - inset, h - inset, 0), (inset, h - inset, 90)):
        for r, alpha in ((46, 200), (32, 140), (18, 100)):
            draw.arc([x - r, y - r, x + r, y + r], a0, a0 + 90, fill=color + (alpha,), width=2)
        draw.ellipse([x - 4, y - 4, x + 4, y + 4], fill=color + (220,))


def _grain(canvas, mask, amount=26, seed=3):
    """Foil texture: fine noise darkens and lightens the lettering a little."""
    rng = random.Random(seed)
    noise = Image.effect_noise(canvas.size, amount).convert("L")
    soft = noise.point(lambda v: 40 if v > 140 else (0 if v > 110 else 30))
    canvas.paste(Image.new("RGB", canvas.size, (255, 255, 255)), (0, 0), ImageChops.multiply(soft, mask))



def _gradient_text(canvas, lines, font, center, stops, line_gap, grain=True):
    """Draw centred lines filled with a vertical gradient plus a soft glow."""
    draw_probe = ImageDraw.Draw(canvas)
    boxes = [draw_probe.textbbox((0, 0), line, font=font) for line in lines]
    heights = [box[3] - box[1] for box in boxes]
    total = sum(heights) + line_gap * (len(lines) - 1)
    mask = Image.new("L", canvas.size, 0)
    mask_draw = ImageDraw.Draw(mask)
    y = center[1] - total // 2
    for line, box, height in zip(lines, boxes, heights):
        x = center[0] - (box[2] - box[0]) // 2 - box[0]
        mask_draw.text((x, y - box[1]), line, font=font, fill=255)
        y += height + line_gap
    bbox = mask.getbbox() or (0, 0, canvas.width, canvas.height)
    gradient = Image.new("RGB", canvas.size)
    strip = _vertical_gradient((canvas.width, bbox[3] - bbox[1] + 1), stops)
    gradient.paste(strip, (0, bbox[1]))
    shadow = ImageChops.offset(mask, 3, 7).filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.8))
    canvas.paste(Image.new("RGB", canvas.size, (0, 0, 0)), (0, 0), shadow)
    glow = mask.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.55))
    canvas.paste(Image.new("RGB", canvas.size, stops[1]), (0, 0), glow)
    canvas.paste(gradient, (0, 0), mask)
    # foil: a bright top edge and fine grain make the lettering look struck in metal
    edge = ImageChops.subtract(mask, ImageChops.offset(mask, 0, 3))
    canvas.paste(Image.new("RGB", canvas.size, stops[0]), (0, 0), edge.point(lambda v: min(255, v * 2)))
    if grain:
        _grain(canvas, mask)
    return bbox


def _fit_lines(name: str, max_width: int, start: int, floor: int):
    """Pick a font size (and one or two lines) so the name fits the card."""
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    words = name.split()
    candidates = [[name]]
    if len(words) > 1:
        best = min(
            range(1, len(words)),
            key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))),
        )
        candidates.append([" ".join(words[:best]), " ".join(words[best:])])
    for lines in candidates:
        for size in range(start, floor - 1, -6):
            font = _name_font(name, size)
            widest = max(probe.textlength(line, font=font) for line in lines)
            if widest <= max_width:
                return lines, font
    return candidates[-1], _name_font(name, floor)


import unicodedata


try:
    from PIL import features as _features
    HAS_RAQM = bool(_features.check("raqm"))
except Exception:  # noqa: BLE001
    HAS_RAQM = False

_DEV_CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh",
    "ज": "j", "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh",
    "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p",
    "फ": "f", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l",
    "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
    "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f",
}
_DEV_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o",
}
_DEV_MATRAS = {
    "ा": "a", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri", "े": "e",
    "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॆ": "e", "ॊ": "o",
}


def devanagari_to_latin(text: str) -> str:
    """Simple Hindi -> English letters (Shreya, Sharma...) for cards."""
    text = unicodedata.normalize("NFC", text)
    out = []
    chars = list(text)
    i = 0
    while i < len(chars):
        ch = chars[i]
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if ch in _DEV_CONS:
            base = _DEV_CONS[ch]
            if nxt == "\u093c":  # nukta
                i += 1
                nxt = chars[i + 1] if i + 1 < len(chars) else ""
            if nxt == "्":  # halant: no vowel
                out.append(base)
                i += 2
                continue
            if nxt in _DEV_MATRAS:
                out.append(base + _DEV_MATRAS[nxt])
                i += 2
                continue
            # inherent "a": dropped at the end of a word, and before a halant-less final
            word_end = nxt == "" or nxt == " " or not ("\u0900" <= nxt <= "\u097f")
            # schwa deletion: "devdas", not "devadas"
            after = chars[i + 2] if i + 2 < len(chars) else ""
            prev = chars[i - 1] if i else ""
            drop = (
                not word_end
                and nxt in _DEV_CONS
                and after in _DEV_MATRAS
                and (prev in _DEV_MATRAS or prev in _DEV_VOWELS)
            )
            keep_a = word_end and base == "y" and chars[i - 1:i] == ["्"]
            out.append(base if ((word_end and not keep_a) or drop) else base + "a")
            i += 1
            continue
        if ch in _DEV_VOWELS:
            out.append(_DEV_VOWELS[ch])
        elif ch in "ंँ":
            out.append("n")
        elif ch == "ः":
            out.append("h")
        elif ch in _DEV_MATRAS:
            out.append(_DEV_MATRAS[ch])
        elif "\u0966" <= ch <= "\u096f":
            out.append(str(ord(ch) - 0x966))
        elif ch == "्" or ch == "\u093c":
            pass
        else:
            out.append(ch)
        i += 1
    return "".join(out)


_KEEP_PUNCT = set(" .'-_&")


def clean_card_name(raw: str) -> str:
    """Turn a decorated name into plain letters the card fonts can draw.

    Styled letters (bold/script/fullwidth) become normal letters, while
    symbols, emoji and stacked combining marks are dropped.
    """
    text = unicodedata.normalize("NFKC", raw)
    if not HAS_RAQM and any("\u0900" <= ch <= "\u097f" for ch in text):
        # Without the 'raqm' text engine Pillow cannot join Hindi letters
        # properly, so write the name in English letters instead.
        text = devanagari_to_latin(text).title()
    out = []
    for ch in text:
        cat = unicodedata.category(ch)
        if cat[0] == "M":
            # keep Devanagari vowel signs, drop decorative marks elsewhere
            if 0x0900 <= ord(ch) <= 0x097F:
                out.append(ch)
            continue
        if cat[0] in "LN" or ch in _KEEP_PUNCT:
            out.append(ch)
    cleaned = " ".join("".join(out).split()).strip(" ._-&'")
    return cleaned[:32]


# ----------------------------------------------------------------------------
# One of a kind looks: every style has its own background, frame and emblem.
# ----------------------------------------------------------------------------

def _rays(canvas, cx, cy, color, count=18, alpha=11):
    w, h = canvas.size
    layer = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(layer)
    for k in range(count):
        a0 = math.tau * k / count
        a1 = a0 + math.tau / count / 2
        far = 1600
        d.polygon([(cx, cy), (cx + math.cos(a0) * far, cy + math.sin(a0) * far), (cx + math.cos(a1) * far, cy + math.sin(a1) * far)], fill=alpha)
    layer = layer.filter(ImageFilter.GaussianBlur(6))
    canvas.paste(Image.new("RGB", canvas.size, color), (0, 0), layer)


def _bg_deco(draw, size, line):
    w, h = size
    for angle in range(205, 336, 5):
        a = math.radians(angle)
        draw.line([(w / 2, h + 40), (w / 2 + math.cos(a) * 1500, h + 40 + math.sin(a) * 1500)], fill=line + (22,), width=1)
    for r in range(120, 1100, 110):
        draw.ellipse([w / 2 - r, h + 40 - r, w / 2 + r, h + 40 + r], outline=line + (26,), width=1)


def _frame_deco(draw, size, line):
    w, h = size
    draw.rectangle([56, 56, w - 56, h - 56], outline=line, width=3)
    draw.rectangle([80, 80, w - 80, h - 80], outline=line + (120,), width=1)
    for (x, y, sx, sy) in ((56, 56, 1, 1), (w - 56, 56, -1, 1), (56, h - 56, 1, -1), (w - 56, h - 56, -1, -1)):
        for k, step in enumerate((0, 22, 44)):
            pts = [(x + sx * step, y + sy * (110 - step)), (x + sx * step, y + sy * step), (x + sx * (110 - step), y + sy * step)]
            draw.line(pts, fill=line + (255 - 60 * k,), width=3 - (k > 1))


def _emblem_deco(draw, cx, cy, line):
    for k in range(48):
        a = math.tau * k / 48
        r0, r1 = 62, 112 if k % 2 == 0 else 92
        draw.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * r1, cy + math.sin(a) * r1)], fill=line + (230,), width=2)
    pts = [(cx + math.cos(math.tau * k / 6 + math.pi / 6) * 66, cy + math.sin(math.tau * k / 6 + math.pi / 6) * 66) for k in range(6)]
    draw.polygon(pts, outline=line + (255,))
    draw.ellipse([cx - 118, cy - 118, cx + 118, cy + 118], outline=line + (120,), width=1)
    for dy in (-1, 1):
        draw.polygon([(cx - 40, cy + dy * 140), (cx, cy + dy * 158), (cx + 40, cy + dy * 140)], outline=line + (230,))


def _bg_damask(draw, size, line):
    w, h = size
    for row, y in enumerate(range(0, h + 120, 120)):
        for x in range(-60 + (row % 2) * 60, w + 120, 120):
            draw.ellipse([x - 38, y - 38, x + 38, y + 38], outline=line + (22,), width=1)
            draw.polygon([(x, y - 22), (x + 22, y), (x, y + 22), (x - 22, y)], outline=line + (26,))


def _frame_scallop(draw, size, line):
    w, h = size
    draw.rectangle([62, 62, w - 62, h - 62], outline=line, width=3)
    draw.rectangle([96, 96, w - 96, h - 96], outline=line + (110,), width=1)
    for x in range(80, w - 70, 34):
        for y in (62, h - 62):
            draw.arc([x - 14, y - 14, x + 14, y + 14], 0 if y < h / 2 else 180, 180 if y < h / 2 else 360, fill=line + (200,), width=2)
    for y in range(80, h - 70, 34):
        for x in (62, w - 62):
            draw.arc([x - 14, y - 14, x + 14, y + 14], 270 if x < w / 2 else 90, 90 if x < w / 2 else 270, fill=line + (200,), width=2)
    _corners(draw, size, 50, line)


def _emblem_seal(draw, cx, cy, line, fill):
    # ribbon tails first, then a scalloped wax seal
    for side in (-1, 1):
        draw.polygon([(cx + side * 22, cy + 70), (cx + side * 86, cy + 170), (cx + side * 58, cy + 160), (cx + side * 40, cy + 188), (cx + side * 2, cy + 90)], fill=line + (200,), outline=line + (255,))
    pts = []
    for k in range(40):
        a = math.tau * k / 40
        r = 112 + (7 if k % 2 == 0 else 0)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    draw.polygon(pts, fill=fill + (255,), outline=line + (255,))
    draw.ellipse([cx - 92, cy - 92, cx + 92, cy + 92], outline=line + (255,), width=3)
    draw.ellipse([cx - 80, cy - 80, cx + 80, cy + 80], outline=line + (130,), width=1)


def _bg_geometry(draw, size, line):
    w, h = size
    for x in range(-120, w + 120, 90):
        draw.line([(x, 0), (x + h * 0.6, h)], fill=line + (14,), width=1)
        draw.line([(x + h * 0.6, 0), (x, h)], fill=line + (14,), width=1)
    rng = random.Random(11)
    pts = [(rng.randint(120, w - 120), rng.randint(120, h - 120)) for _ in range(26)]
    for i, p in enumerate(pts):
        q = pts[(i * 5 + 3) % len(pts)]
        draw.line([p, q], fill=line + (26,), width=1)
        draw.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=line + (90,))


def _frame_geometry(draw, size, line):
    w, h = size
    draw.rectangle([58, 58, w - 58, h - 58], outline=line, width=3)
    draw.rectangle([78, 78, w - 78, h - 78], outline=line + (90,), width=1)
    for (x, y, sx, sy) in ((58, 58, 1, 1), (w - 58, 58, -1, 1), (58, h - 58, 1, -1), (w - 58, h - 58, -1, -1)):
        draw.polygon([(x, y), (x + sx * 86, y), (x, y + sy * 86)], outline=line + (230,))
        draw.polygon([(x, y), (x + sx * 46, y), (x, y + sy * 46)], fill=line + (110,))


def _emblem_compass(draw, cx, cy, line):
    pts = []
    for k in range(16):
        a = math.tau * k / 16 - math.pi / 2
        r = 118 if k % 2 == 0 else 44
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    draw.polygon(pts, outline=line + (255,), fill=line + (30,))
    draw.ellipse([cx - 70, cy - 70, cx + 70, cy + 70], outline=line + (200,), width=2)
    draw.ellipse([cx - 134, cy - 134, cx + 134, cy + 134], outline=line + (110,), width=1)


def _bg_floral(draw, size, line):
    w, h = size
    rng = random.Random(5)
    placed = 0
    while placed < 16:
        x, y, r = rng.randint(100, w - 100), rng.randint(100, h - 100), rng.randint(28, 52)
        if 170 < x < w - 170 and 120 < y < h - 120:
            continue  # keep the middle calm so the name stays readable
        for k in range(6):
            a = math.tau * k / 6
            _leaf(draw, x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, a, line, r, r * 0.45, 0.35)
        draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill=line + (60,))
        placed += 1


def _frame_floral(draw, size, line):
    w, h = size
    draw.rounded_rectangle([52, 52, w - 52, h - 52], radius=90, outline=line, width=3)
    draw.rounded_rectangle([76, 76, w - 76, h - 76], radius=70, outline=line + (110,), width=1)
    for (x, y) in ((52, 52), (w - 52, 52), (52, h - 52), (w - 52, h - 52)):
        for k in range(8):
            a = math.tau * k / 8
            _leaf(draw, x + math.cos(a) * 20, y + math.sin(a) * 20, a, line, 26, 11)
        draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill=line + (255,))


def _emblem_flower(draw, cx, cy, line):
    for ring, (count, dist, length) in enumerate(((12, 100, 70), (8, 78, 56))):
        for k in range(count):
            a = math.tau * k / count + ring * 0.2
            _leaf(draw, cx + math.cos(a) * dist, cy + math.sin(a) * dist, a, line, length, length * 0.42)
    draw.ellipse([cx - 54, cy - 54, cx + 54, cy + 54], outline=line + (255,), width=3)


def _bg_celestial(draw, size, line):
    w, h = size
    cx, cy = w // 2, 405
    for r in (170, 250, 340, 440, 560, 690):
        draw.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62], outline=line + (26,), width=1)
    rng = random.Random(9)
    for r in (250, 440, 690):
        a = rng.random() * math.tau
        px, py = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.62
        draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=line + (120,))
    # moon phases along the top
    for k in range(7):
        x = w // 2 + (k - 3) * 78
        draw.ellipse([x - 12, 104 - 12, x + 12, 104 + 12], outline=line + (150,), width=1)
        if k in (1, 2, 3, 4, 5):
            draw.ellipse([x - 12 + (k - 3) * 4, 104 - 12, x + 12 + (k - 3) * 4, 104 + 12], fill=line + (110,))


def _frame_celestial(draw, size, line):
    w, h = size
    draw.rounded_rectangle([54, 54, w - 54, h - 54], radius=24, outline=line, width=3)
    draw.rounded_rectangle([76, 76, w - 76, h - 76], radius=14, outline=line + (100,), width=1)
    for (x, y) in ((54, 54), (w - 54, 54), (54, h - 54), (w - 54, h - 54)):
        _star(draw, x, y, 22, line)


def _emblem_moon(draw, cx, cy, line):
    draw.ellipse([cx - 108, cy - 108, cx + 108, cy + 108], outline=line + (200,), width=2)
    draw.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], outline=line + (90,), width=1)
    draw.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], fill=line + (255,))
    draw.ellipse([cx - 40, cy - 74, cx + 84, cy + 50], fill=(0, 0, 0, 0))
    for dx, dy, r in ((84, -64, 14), (-96, 50, 10), (60, 84, 8)):
        _star(draw, cx + dx, cy + dy, r, line)


def _bg_monogram(draw, size, line, letter):
    w, h = size
    font = _name_font(letter, 980)
    box = draw.textbbox((0, 0), letter, font=font)
    draw.text(((w - (box[2] - box[0])) / 2 - box[0], (h - (box[3] - box[1])) / 2 - box[1] + 60), letter, font=font, fill=line + (16,))


def _frame_monogram(draw, size, line):
    w, h = size
    draw.rectangle([60, 60, w - 60, h - 60], outline=line, width=2)
    draw.rectangle([70, 70, w - 70, h - 70], outline=line + (90,), width=1)
    for x in (60, w - 60):
        for y in (60, h - 60):
            draw.rectangle([x - 12, y - 12, x + 12, y + 12], fill=line + (255,))


def _emblem_monogram(draw, cx, cy, line):
    for r, a in ((110, 255), (94, 110)):
        draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], outline=line + (a,))
    draw.polygon([(cx, cy - 74), (cx + 74, cy), (cx, cy + 74), (cx - 74, cy)], fill=line + (30,))
    for dx in (-1, 1):
        draw.line([(cx + dx * 128, cy), (cx + dx * 210, cy)], fill=line + (200,), width=2)
        _diamond(draw, cx + dx * 224, cy, 8, line)


def _decorate(draw, canvas_size, spec, name, cx, cy):
    """Background pattern, frame and emblem for the style's own look."""
    look = spec["look"]
    line = spec["line"]
    w, h = canvas_size
    if look == "laurel":
        _lattice(draw, canvas_size, line)
        draw.rectangle([50, 50, w - 50, h - 50], outline=line, width=3)
        draw.rectangle([72, 72, w - 72, h - 72], outline=line + (110,), width=1)
        draw.rectangle([92, 92, w - 92, h - 92], outline=line + (60,), width=1)
        _corners(draw, canvas_size, 50, line)
        _filigree(draw, w, h, line)
        _rosette(draw, cx, cy, 78, line)
        _laurel(draw, cx, cy, 118, line)
        _crown(draw, cx, cy - 123, line)
    elif look == "deco":
        _bg_deco(draw, canvas_size, line)
        _frame_deco(draw, canvas_size, line)
        _emblem_deco(draw, cx, cy, line)
    elif look == "baroque":
        _bg_damask(draw, canvas_size, line)
        _frame_scallop(draw, canvas_size, line)
        _emblem_seal(draw, cx, cy, line, spec["bg"][1])
    elif look == "geometry":
        _bg_geometry(draw, canvas_size, line)
        _frame_geometry(draw, canvas_size, line)
        _emblem_compass(draw, cx, cy, line)
    elif look == "floral":
        _bg_floral(draw, canvas_size, line)
        _frame_floral(draw, canvas_size, line)
        _emblem_flower(draw, cx, cy, line)
    elif look == "celestial":
        _bg_celestial(draw, canvas_size, line)
        _frame_celestial(draw, canvas_size, line)
        _emblem_moon(draw, cx, cy, line)
    elif look == "photo":
        _lattice(draw, canvas_size, line)
        draw.rectangle([50, 50, w - 50, h - 50], outline=line, width=3)
        draw.rectangle([72, 72, w - 72, h - 72], outline=line + (110,), width=1)
        _corners(draw, canvas_size, 50, line)
        _filigree(draw, w, h, line)
        for r, a, wd in ((174, 255, 4), (188, 140, 1), (202, 90, 1)):
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=line + (a,), width=wd)
        for k in range(36):
            ang = math.tau * k / 36
            draw.ellipse([cx + math.cos(ang) * 214 - 4, cy + math.sin(ang) * 214 - 4, cx + math.cos(ang) * 214 + 4, cy + math.sin(ang) * 214 + 4], fill=line + (200,))
    else:  # monogram
        _bg_monogram(draw, canvas_size, line, name[0].upper())
        _frame_monogram(draw, canvas_size, line)
        _emblem_monogram(draw, cx, cy, line)



def _circle_photo(data: bytes, diameter: int) -> Image.Image:
    photo = Image.open(io.BytesIO(data))
    photo = ImageOps.exif_transpose(photo).convert("RGB")
    photo = ImageOps.fit(photo, (diameter, diameter), method=Image.LANCZOS, centering=(0.5, 0.35))
    mask = Image.new("L", (diameter * 3, diameter * 3), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, diameter * 3 - 1, diameter * 3 - 1], fill=255)
    mask = mask.resize((diameter, diameter), Image.LANCZOS)  # smooth edge
    result = Image.new("RGBA", (diameter, diameter), (0, 0, 0, 0))
    result.paste(photo, (0, 0), mask)
    return result


def render_card(name: str, style: str = "gold", photo: bytes | None = None) -> bytes:
    """Return PNG bytes of a premium name card (every style has its own look).

    With `photo` the picture sits in a big round frame where the initial would be.
    """
    spec = STYLES[style]
    name = clean_card_name(name) or "Bloomora"
    width, height = CARD_SIZE
    cx, cy = width // 2, 405
    canvas = _radial(CARD_SIZE, *spec["bg"])
    layer = Image.new("RGBA", CARD_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    line = spec["line"]
    seed = sum(map(ord, name))

    if photo:
        cy = 442
        _decorate(draw, CARD_SIZE, dict(spec, look="photo"), name, cx, cy)
    else:
        _decorate(draw, CARD_SIZE, spec, name, cx, cy)
    _sparkles(draw, CARD_SIZE, spec["dim"], seed=seed, keep_out=[(120, 110, width - 120, 690 if photo else 580), (120, 700 if photo else 600, width - 120, 960), (120, height - 300, width - 120, height - 120)])

    label_font = _font("Poppins-Medium.ttf", 30)
    label = "B L O O M O R A"
    label_width = draw.textlength(label, font=label_font)
    draw.text(((width - label_width) / 2, 150), label, font=label_font, fill=spec["dim"] + (255,))
    _divider(draw, width // 2, 215, 250, line)

    sub_font = _font("Poppins-Light.ttf", 28)
    sub = spec["tag"]
    sub_width = draw.textlength(sub, font=sub_font)
    draw.text(((width - sub_width) / 2, height - 210), sub, font=sub_font, fill=spec["dim"] + (255,))
    _divider(draw, width // 2, height - 255, 250, line)
    serial = "N\u00ba %04d  \u00b7  LIMITED EDITION" % (sum(ord(ch) * (i + 3) for i, ch in enumerate(name)) % 10000)
    serial_font = _font("Poppins-Light.ttf", 22)
    serial_width = draw.textlength(serial, font=serial_font)
    draw.text(((width - serial_width) / 2, height - 165), serial, font=serial_font, fill=spec["dim"] + (190,))

    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    _bokeh(canvas, spec["text"][1], seed)
    _vignette(canvas)
    _sheen(canvas, spec["text"][0])
    if spec["rays"]:
        _rays(canvas, width // 2, height // 2 + 40, spec["text"][1])
    _glass_panel(canvas, [96, 690 if photo else 585, width - 96, 950 if photo else 885], line)
    lines, font = _fit_lines(name, width - 240, start=170 if photo else 230, floor=70)
    name_y = height // 2 + (130 if photo else 40)
    box = _gradient_text(canvas, lines, font, (width // 2, name_y), _chrome(spec["text"]), 18)
    _flare(canvas, box[0] + 8, box[1] + 6, 46, spec["text"][0])
    _flare(canvas, box[2] - 20, box[3] - 18, 30, spec["text"][0])
    if photo:
        ring = _circle_photo(photo, 330)
        canvas.paste(ring, (cx - 165, cy - 165), ring)
    else:  # initial inside the emblem
        initial_font = _name_font(name[0], 84)
        _gradient_text(canvas, [name[0].upper()], initial_font, (cx, cy), _chrome(spec["text"]), 0, grain=False)
    top = ImageDraw.Draw(canvas, "RGBA")
    _flourish(top, width // 2, min(box[3] + 60, 925 if photo else 860), line)

    out = io.BytesIO()
    canvas.save(out, "PNG", optimize=True)
    return out.getvalue()


def render_collage(name: str, lock: set[str] | None = None) -> bytes:
    """One picture with every card style side by side, numbered."""
    lock = lock or set()
    cols = 4
    thumb = (360, 450)
    keys = list(STYLES)
    rows = (len(keys) + cols - 1) // cols
    pad, head = 24, 110
    width = cols * thumb[0] + (cols + 1) * pad
    height = head + rows * (thumb[1] + 70) + pad
    sheet = _radial((width, height), (30, 26, 36), (8, 8, 12))
    draw = ImageDraw.Draw(sheet)
    title_font = _font("Poppins-Medium.ttf", 34)
    label_font = _font("Poppins-Light.ttf", 26)
    title = "C H O O S E   Y O U R   C A R D"
    tw = draw.textlength(title, font=title_font)
    draw.text(((width - tw) / 2, 36), title, font=title_font, fill=(214, 182, 110))
    for index, key in enumerate(keys):
        data = render_card(name, key)
        image = Image.open(io.BytesIO(data)).convert("RGB").resize(thumb, Image.LANCZOS)
        x = pad + (index % cols) * (thumb[0] + pad)
        y = head + (index // cols) * (thumb[1] + 70)
        if key in lock:
            image = Image.blend(image, Image.new("RGB", thumb, (0, 0, 0)), 0.45)
        sheet.paste(image, (x, y))
        draw.rectangle([x - 1, y - 1, x + thumb[0], y + thumb[1]], outline=(214, 182, 110), width=1)
        label = f"{index + 1}  {key.upper()}" + ("   LOCKED" if key in lock else "")
        lw = draw.textlength(label, font=label_font)
        draw.text((x + (thumb[0] - lw) / 2, y + thumb[1] + 16), label, font=label_font, fill=(214, 182, 110))
    out = io.BytesIO()
    sheet.save(out, "JPEG", quality=88)
    return out.getvalue()



# Fixed-date festivals (month, day). Moving festivals (Diwali, Holi, Eid...) change
# every year: add them to FESTIVALS_BY_DATE as (year, month, day): "GREETING".
FESTIVALS = {
    (1, 1): "H A P P Y   N E W   Y E A R",
    (1, 26): "H A P P Y   R E P U B L I C   D A Y",
    (2, 14): "H A P P Y   V A L E N T I N E ' S",
    (8, 15): "H A P P Y   I N D E P E N D E N C E   D A Y",
    (12, 24): "M E R R Y   C H R I S T M A S",
    (12, 25): "M E R R Y   C H R I S T M A S",
    (12, 31): "H A P P Y   N E W   Y E A R ' S   E V E",
}
FESTIVALS_BY_DATE = {
    # (2027, 3, 22): "H A P P Y   H O L I",
}
FESTIVAL_STYLE = {(2, 14): "ruby", (12, 24): "emerald", (12, 25): "emerald", (8, 15): "platinum"}
AUTO_MARK = "bloomora-auto"


def banner_theme(today=None) -> tuple[str, str | None]:
    """(style, greeting) for today: a festival if there is one, else a weekday look."""
    import datetime

    today = today or datetime.date.today()
    greeting = FESTIVALS_BY_DATE.get((today.year, today.month, today.day)) or FESTIVALS.get((today.month, today.day))
    keys = list(STYLES)
    if greeting:
        return FESTIVAL_STYLE.get((today.month, today.day), keys[today.toordinal() % len(keys)]), greeting
    return keys[today.weekday() % len(keys)], None


def render_banner(style: str = "gold", greeting: str | None = None) -> bytes:
    """Welcome banner shown above the /start menu."""
    spec = STYLES[style]
    width, height = BANNER_SIZE
    canvas = _radial(BANNER_SIZE, *spec["bg"])
    layer = Image.new("RGBA", BANNER_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    line = spec["line"]
    _lattice(draw, BANNER_SIZE, line)
    draw.rectangle([34, 34, width - 34, height - 34], outline=line, width=3)
    draw.rectangle([52, 52, width - 52, height - 52], outline=line + (110,), width=1)
    _corners(draw, BANNER_SIZE, 34, line)
    _sparkles(draw, BANNER_SIZE, spec["dim"], seed=7, keep_out=[(150, 100, width - 150, 200), (150, 200, width - 150, 470), (300, 480, width - 300, 600)])

    small = _font("Poppins-Medium.ttf", 28)
    text = "N A M E   S T U D I O"
    text_width = draw.textlength(text, font=small)
    draw.text(((width - text_width) / 2, 130), text, font=small, fill=spec["dim"] + (255,))
    _diamond(draw, int((width - text_width) / 2) - 36, 146, 8, line)
    _diamond(draw, int((width + text_width) / 2) + 36, 146, 8, line)
    _divider(draw, width // 2, 505, 300, line)
    tag_font = _font("Poppins-Light.ttf", 30)
    tag = greeting or "Dress your name in luxury"
    tag_width = draw.textlength(tag, font=tag_font)
    draw.text(((width - tag_width) / 2, 545), tag, font=tag_font, fill=spec["dim"] + (255,))

    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    _bokeh(canvas, spec["text"][1], 21)
    _gradient_text(canvas, ["Bloomora"], _font("CrimsonText-SemiBoldItalic.ttf", 230), (width // 2, 330), _chrome(spec["text"]), 0)
    _flare(canvas, 330, 250, 42, spec["text"][0])

    from PIL import PngImagePlugin

    meta = PngImagePlugin.PngInfo()
    meta.add_text(AUTO_MARK, "1")
    out = io.BytesIO()
    canvas.save(out, "PNG", optimize=True, pnginfo=meta)
    return out.getvalue()


def _is_auto(path: str) -> bool:
    try:
        with Image.open(path) as image:
            return AUTO_MARK in getattr(image, "text", {})
    except Exception:  # noqa: BLE001
        return False


def custom_banner() -> str | None:
    """A banner you put in assets/ yourself (png or jpg). Auto-made ones do not count."""
    for candidate in ("banner.jpg", "banner.jpeg", "banner.png"):
        path = os.path.join(ASSET_DIR, candidate)
        if os.path.exists(path) and not _is_auto(path):
            return path
    return None


def ensure_banner(today=None) -> str | None:
    """Return today's banner path: your own logo, else a fresh daily/festival banner."""
    own = custom_banner()
    if own:
        return own
    style, greeting = banner_theme(today)
    slug = re.sub(r"[^a-z0-9]+", "-", (greeting or "daily").lower()).strip("-")
    path = os.path.join(ASSET_DIR, f"auto-{style}-{slug}.png")
    if os.path.exists(path):
        return path
    try:
        os.makedirs(ASSET_DIR, exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(render_banner(style, greeting))
        return path
    except Exception as error:  # noqa: BLE001
        print(f"[Bloomora] Could not create the banner: {type(error).__name__}: {error}")
        return None
