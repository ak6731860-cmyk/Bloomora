"""Premium name cards and the welcome banner, drawn with Pillow."""

import io
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE, "fonts")
ASSET_DIR = os.path.join(BASE, "assets")
BANNER_PATH = os.path.join(ASSET_DIR, "banner.png")

CARD_SIZE = (1080, 1350)
BANNER_SIZE = (1280, 720)

STYLES = {
    "gold": {
        "label": "🖤 Gold Noir",
        "bg": ((26, 20, 12), (6, 6, 8)),
        "text": ((250, 232, 170), (212, 170, 80), (146, 104, 34)),
        "line": (201, 162, 74),
        "dim": (150, 124, 70),
    },
    "rose": {
        "label": "🌸 Rose Pearl",
        "bg": ((252, 243, 238), (240, 212, 208)),
        "text": ((238, 176, 154), (183, 110, 121), (128, 66, 80)),
        "line": (183, 110, 121),
        "dim": (170, 120, 125),
    },
    "violet": {
        "label": "🔮 Midnight Violet",
        "bg": ((70, 36, 120), (16, 10, 40)),
        "text": ((255, 255, 255), (208, 190, 255), (150, 124, 232)),
        "line": (190, 170, 245),
        "dim": (140, 120, 200),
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


def _gradient_text(canvas, lines, font, center, stops, line_gap):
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
    glow = mask.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.55))
    canvas.paste(Image.new("RGB", canvas.size, stops[1]), (0, 0), glow)
    canvas.paste(gradient, (0, 0), mask)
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


def render_card(name: str, style: str = "gold") -> bytes:
    """Return PNG bytes of a premium name card."""
    spec = STYLES[style]
    name = " ".join(name.split())[:32] or "Bloomora"
    width, height = CARD_SIZE
    canvas = _radial(CARD_SIZE, *spec["bg"])
    layer = Image.new("RGBA", CARD_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    line = spec["line"]
    draw.rectangle([50, 50, width - 50, height - 50], outline=line, width=3)
    draw.rectangle([72, 72, width - 72, height - 72], outline=line + (110,), width=1)
    _corners(draw, CARD_SIZE, 50, line)
    _sparkles(draw, CARD_SIZE, spec["dim"], seed=sum(map(ord, name)), keep_out=[(120, 110, width - 120, 260), (120, 430, width - 120, 920), (120, height - 300, width - 120, height - 150)])

    label_font = _font("Poppins-Medium.ttf", 30)
    label = "B L O O M O R A"
    label_width = draw.textlength(label, font=label_font)
    draw.text(((width - label_width) / 2, 150), label, font=label_font, fill=spec["dim"] + (255,))
    _divider(draw, width // 2, 215, 250, line)

    sub_font = _font("Poppins-Light.ttf", 28)
    sub = "S I G N A T U R E   N A M E"
    sub_width = draw.textlength(sub, font=sub_font)
    draw.text(((width - sub_width) / 2, height - 210), sub, font=sub_font, fill=spec["dim"] + (255,))
    _divider(draw, width // 2, height - 255, 250, line)

    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    lines, font = _fit_lines(name, width - 240, start=230, floor=70)
    _gradient_text(canvas, lines, font, (width // 2, height // 2 - 10), spec["text"], 18)

    out = io.BytesIO()
    canvas.save(out, "PNG", optimize=True)
    return out.getvalue()


def render_banner() -> bytes:
    """Welcome banner shown above the /start menu."""
    spec = STYLES["gold"]
    width, height = BANNER_SIZE
    canvas = _radial(BANNER_SIZE, *spec["bg"])
    layer = Image.new("RGBA", BANNER_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    line = spec["line"]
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
    tag = "Dress your name in luxury"
    tag_width = draw.textlength(tag, font=tag_font)
    draw.text(((width - tag_width) / 2, 545), tag, font=tag_font, fill=spec["dim"] + (255,))

    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    _gradient_text(canvas, ["Bloomora"], _font("CrimsonText-SemiBoldItalic.ttf", 230), (width // 2, 330), spec["text"], 0)

    out = io.BytesIO()
    canvas.save(out, "PNG", optimize=True)
    return out.getvalue()


def ensure_banner() -> str | None:
    """Return the banner path, creating a default one if there is none.

    Drop your own logo at assets/banner.png (or .jpg) to replace it.
    """
    for candidate in ("banner.jpg", "banner.jpeg", "banner.png"):
        path = os.path.join(ASSET_DIR, candidate)
        if os.path.exists(path):
            return path
    try:
        os.makedirs(ASSET_DIR, exist_ok=True)
        with open(BANNER_PATH, "wb") as handle:
            handle.write(render_banner())
        return BANNER_PATH
    except Exception as error:  # noqa: BLE001
        print(f"[Bloomora] Could not create the banner: {type(error).__name__}: {error}")
        return None
