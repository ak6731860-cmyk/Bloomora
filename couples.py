"""Couple / friend names: two names joined by a symbol, in many designs."""

import re

from styles import NAME_FONTS, stylize_name

CONNECTORS = [
    "♡", "♥", "💞", "💕", "✦", "⚭", "&", "×", "❤️", "💍", "🌹", "∞", "⋆", "ꨄ",
    "💘", "🕊", "❣", "🤍", "🦋", "✧", "⸜♡⸝", "🪽", "💫", "🥂", "🔐", "☾", "🧿", "🍓",
    "🎀", "୨ৎ", "𝜗ৎ", "⟡🎀⟡", "˚ʚ🎀ɞ˚",
]
FRAMES = [
    ("", ""), ("♡ ", " ♡"), ("꧁ ", " ꧂"), ("⋆｡˚ ", " ˚｡⋆"), ("༺ ", " ༻"),
    ("˚⊱🎀⊰˚ ", " ˚⊱🎀⊰˚"), ("🌹 ", " 🌹"), ("✦ ", " ✦"), ("𝄞 ", " 𝄞"),
    ("⟡ ", " ⟡"), ("🦢 ", " 🦢"), ("♛ ", " ♛"),
    ("۶ৎ𐙚⋆.𐙚 ̊𝜗ৎ ", " ۶ৎ𐙚⋆.𐙚 ̊𝜗ৎ"), ("⋆｡˚ʚ🎀ɞ˚｡⋆ ", " ⋆｡˚ʚ🎀ɞ˚｡⋆"), ("˚₊‧꒰ა 🎀 ໒꒱ ‧₊˚ ", " ˚₊‧꒰ა 🎀 ໒꒱ ‧₊˚"), ("୨ৎ─⋆𐙚₊˚⊹♡ ", " ♡⊹˚₊𐙚⋆─୨ৎ"),
]

_SPLIT = re.compile(
    r"\s*(?:&|\+|,|/|×|♡|♥|❤️?|💕|💞|\band\b|\bx\b|\bऔर\b)\s*", re.IGNORECASE
)


def split_names(text: str) -> tuple[str, str] | None:
    """'Aria & Kabir' -> ('Aria', 'Kabir'). None if there are not two names."""
    parts = [part.strip() for part in _SPLIT.split(text) if part.strip()]
    if len(parts) < 2:
        words = text.split()
        parts = words if len(words) == 2 else []
    if len(parts) != 2 or any(len(part) > 15 for part in parts):
        return None
    return parts[0], parts[1]


def couple_designs(first: str, second: str, count: int = 24) -> list[str]:
    designs: list[str] = []
    seen: set[str] = set()
    fonts = len(NAME_FONTS)
    for step in range(count * 3):
        mapping = NAME_FONTS[(step * 5 + len(first) * 3 + len(second)) % fonts][1]
        link = CONNECTORS[step % len(CONNECTORS)]
        left, right = FRAMES[(step * 7) % len(FRAMES)]
        design = f"{left}{stylize_name(first, mapping)} {link} {stylize_name(second, mapping)}{right}"
        if design not in seen and len(design) <= 120:
            seen.add(design)
            designs.append(design)
        if len(designs) == count:
            break
    return designs
