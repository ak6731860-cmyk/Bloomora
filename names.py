"""Premium Name Boutique: a few focused sections, every name one of a kind.

Each name gets its own font AND its own frame (cute combos, symbols, ornaments),
and words such as moon, star, rose, swan become real symbols inside the name.
"""

from math import gcd

from styles import MIX_FRAMES, NAME_FONTS, mix_name, stylize_name
from vaults import symbolize_name


def S(mark: str) -> tuple[str, str]:
    """Same ornament on both sides."""
    return (f"{mark} ", f" {mark}")


# ----------------------------------------------------------------------------
# Frames: (left, right). Cute combos come from emojicombos.com + our own.
# ----------------------------------------------------------------------------

ROYAL_FRAMES = [
    ("꧁༺ 👑 ", " 👑 ༻꧂"), ("♛『 ", " 』♛"), ("༺♕ ", " ♕༻"), ("⚜️ ❖ ", " ❖ ⚜️"),
    ("🏰 ✦ ", " ✦ 🏰"), ("【👑】 ", " 【👑】"), ("🦁 ♛ ", " ♛ 🦁"), ("༻✦༺ ", " ༻✦༺"),
    ("⁺‧₊˚ ཐི⋆♱⋆ཋྀ ˚₊‧⁺ ", " ⁺‧₊˚ ཐི⋆♱⋆ཋྀ ˚₊‧⁺"), ("💎 ⟡ ", " ⟡ 💎"),
    ("♚✧ ", " ✧♚"), ("🥂 ❖ ", " ❖ 🥂"), ("◤ ", " ◥"), ("🏆 ⚜ ", " ⚜ 🏆"),
]

NOIR_FRAMES = [
    ("🖤 ✦ ", " ✦ 🖤"), ("⟦ ", " ⟧"), ("◢◤ ", " ◥◣"), ("🦇 ", " 🦇"),
    ("☠ ⋆ ", " ⋆ ☠"), ("🐺 ♱ ", " ♱ 🐺"), ("⛓ ", " ⛓"), ("🥀 ⟡ ", " ⟡ 🥀"),
    (".⋆♱⃓ ", " ♱⋆."), ("⚔ ᛫ ", " ᛫ ⚔"), ("🔥 ◆ ", " ◆ 🔥"), ("🐉 ", " 🐉"),
    ("▓▒░ ", " ░▒▓"), ("🗡 ⸸ ", " ⸸ 🗡"),
]

CELESTIAL_FRAMES = [
    ("𓏲🪽˚. ˖ ", " ˖ .˚🪽𓏲"), ("⋆｡‧˚ʚ ", " ɞ˚‧｡⋆"), ("☾ ⋆ ", " ⋆ ☽"),
    ("✦ ݁˖ ", " ˖ ݁✦"), ("₊˚⊹ 🎐 ˖ ", " ˖ 🎐 ⊹˚₊"), ("🌙 ✧ ", " ✧ 🌙"),
    ("𝜗𝜚⋆₊˚ ", " ˚₊⋆𝜗𝜚"), ("⋆｡𖦹°⭒˚｡⋆ ", " ⋆｡˚⭒°𖦹｡⋆"), ("☆✮★ ", " ★✮☆"),
    (".𖥔 ݁ 🪐˖ ", " ˖🪐 ݁𖥔."), ("🔮 ✧ ", " ✧ 🔮"), ("🪽 ⟡ ", " ⟡ 🪽"),
    ("⋆˚꩜｡ ", " ｡꩜˚⋆"), ("༄ ⋆ ", " ⋆ ༄"),
]

FLORAL_FRAMES = [
    ("🌹 ❀ ", " ❀ 🌹"), ("❀⋆.ೃ࿔*:･ ", " ･:*࿔ೃ.⋆❀"), ("₊⋆·˚🪷.‧₊˚ ", " 🦢༉‧₊˚."),
    ("🌷͙֒ ✧ ", " ✧ 🌷͙֒"), ("°❀⋆ ", " ⋆❀°"), ("🌸 ⸝⸝ ", " ⸝⸝ 🌸"),
    ("˚˖𓍢ִ໋🌷͙֒✧˚.🎀༘⋆ ", " ⋆༘🎀.˚✧🌷͙֒𓍢ִ໋˖˚"), ("🦢 ˖ ", " ˖ 🦢"), ("ʚ🌺ɞ ", " ʚ🌺ɞ"),
    ("⚘ ", " ⚘"), ("🥀 ⋆ ", " ⋆ 🥀"), ("🦋 ❀ ", " ❀ 🦋"), ("❦ ", " ❦"), ("💐 ✿ ", " ✿ 💐"),
]

CUTE_FRAMES = [
    ("⋆｡˚ʚ🍓ɞ˚｡⋆ ", " ⋆｡˚ʚ🍓ɞ˚｡⋆"), ("˚⊱🎀⊰˚ ", " ˚⊱🎀⊰˚"), ("𐙚🧸ྀི ", " ⋆˚࿔"),
    ("⋆˚࿔ ", " 𝜗𝜚˚⋆"), ("꒰ঌ ", " ໒꒱"), ("•∘˙⊹. ꒰ঌ ", " ໒꒱ .⊹˙∘•"),
    ("🐇𓍢ִ໋ ", " 🌷͙֒🪐"), ("˖ ݁𖥔 ݁˖ 𐙚 ", " 𐙚 ˖ ݁𖥔 ݁˖"), ("૮₍˶ᵔ ᵕ ᵔ˶₎ა ", " ♡"),
    ("⊹ ࣪ ˖ ", " ˖ ࣪ ⊹"), (". ˖ ꒰𑁬 ♡ ໒꒱ ˖ . ", " . ˖ ꒰໒ ♡ 𑁬꒱ ˖ ."), ("⟡ ݁₊ . ", " . ₊݁ ⟡"),
    ("♡ . — ꒰ ", " ꒱ — . ♡"), ("⋆⁺₊⋆ ☾ ", " ☽ ⋆⁺₊⋆"), ("₍^. .^₎⟆ ", " ⟅₍^. .^₎"),
    ("🐾 ˖ ", " ˖ 🐾"), ("ᓚᘏᗢ ", " ᓚᘏᗢ"), ("ᯓ★ ", " ★ᯓ"),
]

NEON_FRAMES = [
    ("▌│█║▌║▌ ", " ║▌║▌║█│▌"), ("【⚡】 ", " 【⚡】"), ("⛩️ 彡 ", " 彡 ⛩️"),
    ("☆ミ ", " ミ☆"), ("🎮 ◆ ", " ◆ 🎮"), ("🤖 ⚙ ", " ⚙ 🤖"), ("⌬ ", " ⌬"),
    ("💠 ", " 💠"), ("≪ ", " ≫"), ("🌸 ⸝⸝ ", " ⸝⸝ 🌸"), ("★彡 ", " 彡★"),
    ("🍥 ", " 🍥"), ("◥꧁ ", " ꧂◤"), ("⚡ ⟡ ", " ⟡ ⚡"),
]

DESI_FRAMES = [
    ("🪔 ✦ ", " ✦ 🪔"), ("ॐ ✦ ", " ✦ ॐ"), ("🏯 ❖ ", " ❖ 🏯"), ("꧁ ", " ꧂"),
    ("🕌 ⋆ ", " ⋆ 🕌"), ("🌺 ༻ ", " ༺ 🌺"), ("🦚 ❀ ", " ❀ 🦚"), ("🔱 ", " 🔱"),
    ("❖ ✧ ", " ✧ ❖"), ("⚜️ ", " ⚜️"), ("🌹 ༄ ", " ༄ 🌹"), ("🎶 ♬ ", " ♬ 🎶"),
    ("💫 ⸙ ", " ⸙ 💫"), ("🐘 ❖ ", " ❖ 🐘"),
]

LOVE_FRAMES = [
    ("˗ˋˏ༺❤︎༻ˎˊ˗ ", " ˗ˋˏ༺❤︎༻ˎˊ˗"), ("💞 ✦ ", " ✦ 💞"), ("ʚ♡ɞ ", " ʚ♡ɞ"),
    ("💌 ⟡ ", " ⟡ 💌"), ("♡⃛ ", " ♡⃛"), ("🍓 ⋆ ", " ⋆ 🍓"), ("🎀 ♡ ", " ♡ 🎀"),
    ("💗 ˖ ", " ˖ 💗"), ("꒰♡꒱ ", " ꒰♡꒱"), ("🍒 ⸝⸝ ", " ⸝⸝ 🍒"), ("🧸 ♡ ", " ♡ 🧸"),
    ("♡ ᨳଓ ", " ᨳଓ ♡"), ("🕊 ♡ ", " ♡ 🕊"), ("💋 ⋆ ", " ⋆ 💋"),
]

MIX_NAMES = [
    "Hyper Noir", "Zephyr Muse", "Velvet Kael", "Nyx Aurelia", "Cyrus Vale",
    "Lynx Royale", "Saphira Moon", "Axel Reverie", "Luxe Seraph", "Kairo Vesper",
    "Mystic Ryn", "Jaxon Noir",
]

# (key, title, tagline, frames, twelve names)
CATEGORIES = [
    (
        "royal", "👑 Royal Opulence", "Crowns, gems and sovereign elegance",
        ROYAL_FRAMES,
        [
            "Aurelian Crown", "Sovereign Aurelia", "Imperial Verona", "Regalia Noir",
            "Duchess Aurelle", "Monarch Vesper", "Empress Valoria", "Dynasty Lumiere",
            "Sapphire Dynasty", "Emerald Sovereign", "Platinum Reverie", "Pearl Imperium",
        ],
    ),
    (
        "noir", "🖤 Noir & Fierce", "Velvet shadows, bold and unforgettable",
        NOIR_FRAMES,
        [
            "Noir Seraphim", "Midnight Sovereign", "Velvet Requiem", "Raven Empress",
            "Nocturne Valkyrie", "Eclipse Baron", "Phoenix Dominion", "Titan Aurelius",
            "Inferno Sovereign", "Draco Imperator", "Viper Royale", "Alpha Dynasty",
        ],
    ),
    (
        "celestial", "🌙 Celestial Dream", "Moonlight, angels and midnight skies",
        CELESTIAL_FRAMES,
        [
            "Moon Angel", "Star Seraphine", "Celestia Noir", "Orion Reverie",
            "Nebula Aurelia", "Eclipse Seraphine", "Aurora Zenith", "Lunara Eternal",
            "Oracle Vesper", "Archangel Vesper", "Halo Maison", "Galaxia Veil",
        ],
    ),
    (
        "floral", "🌹 Floral Atelier", "Petals, perfume and swan-soft grace",
        FLORAL_FRAMES,
        [
            "Rose Sovereign", "Peony Dynasty", "Orchid Empress", "Jasmine Couture",
            "Lotus Muse", "Camellia Noir", "Magnolia Muse", "Wisteria Royale",
            "Swan Aurelia", "Ballerina Noir", "Butterfly Reverie", "Dahlia Maison",
        ],
    ),
    (
        "cute", "🧸 Cute Symbols", "Soft names where words turn into symbols",
        CUTE_FRAMES,
        [
            "Moon Bunny", "Star Butterfly", "Crown Heart", "Rose Cloud",
            "Strawberry Moon", "Cherry Angel", "Bunny Star", "Magic Heart",
            "Teddy Sparkle", "Kitty Cloud", "Lotus Moon", "Bow Princess",
        ],
    ),
    (
        "love", "💞 Love & Soft", "Coquette, romantic and cashmere-smooth",
        LOVE_FRAMES,
        [
            "Beloved Aurelia", "Amour Noir", "Valentine Sovereign", "Sweetheart Royale",
            "Honey Serenity", "Pearlie Dream", "Cashmere Soul", "Blush Reverie",
            "Angelique Bloom", "Silk Serenade", "Vanilla Aurora", "Cupid Empress",
        ],
    ),
    (
        "neon", "⚡ Neon & Anime", "Electric, futuristic and moonlit rooftops",
        NEON_FRAMES,
        [
            "Neon Sovereign", "Cipher Aurelia", "Quantum Vesper", "Pixel Monarch",
            "Hologram Noir", "Synth Dynasty", "Sakura Sovereign", "Kitsune Reverie",
            "Ronin Aurelia", "Shinobi Noir", "Tsuki Seraphine", "Kaiju Royale",
        ],
    ),
    (
        "mix", "🌀 Signature Mix", "Look-alike letters from many alphabets",
        MIX_FRAMES, MIX_NAMES,
    ),
    (
        "desi", "🪔 Desi Royal", "Rajwada shaan with a modern edge",
        DESI_FRAMES,
        [
            "Maharaja Noir", "Rajkumari Aurelia", "Nawab Reverie", "Begum Dynasty",
            "Shehzada Royale", "Malika Sovereign", "Rajwada Muse", "Sultana Opulence",
            "Mehfil Maharani", "Badshah Eternal", "Nazakat Noir", "Ishq Aurelia",
        ],
    ),
]


def _font_step(count: int) -> int:
    step = 7
    while gcd(step, count) != 1:
        step += 1
    return step


def _build_designs() -> list[tuple[str, str, str]]:
    """Give every name its own font and frame (no two designs repeat)."""
    step = _font_step(len(NAME_FONTS))
    designs = []
    seen_pairs = set()
    seen_text = set()
    position = 0
    for key, _title, _tagline, frames, names in CATEGORIES:
        for index, name in enumerate(names):
            prefix, suffix = frames[index % len(frames)]
            font_index = (position * step) % len(NAME_FONTS)
            shown = symbolize_name(name)
            while True:
                pair = (font_index, prefix, suffix)
                if key == "mix":
                    text = f"{prefix}{mix_name(shown, position)}{suffix}"
                else:
                    text = f"{prefix}{stylize_name(shown, NAME_FONTS[font_index][1])}{suffix}"
                if pair not in seen_pairs and text not in seen_text:
                    break
                font_index = (font_index + 1) % len(NAME_FONTS)
            seen_pairs.add(pair)
            seen_text.add(text)
            designs.append((key, name, text))
            position += 1
    return designs


NAME_DESIGNS = _build_designs()
NICKNAMES = [name for _, name, _ in NAME_DESIGNS]


def category_index(key: str) -> int:
    for index, category in enumerate(CATEGORIES):
        if category[0] == key:
            return index
    raise KeyError(key)


def get_category(index: int) -> tuple[str, str, str, list[tuple[str, str]]]:
    """Return (key, title, tagline, [(plain name, designed name), ...])."""
    key, title, tagline, _frames, _names = CATEGORIES[index]
    entries = [(name, text) for cat, name, text in NAME_DESIGNS if cat == key]
    return key, title, tagline, entries
