"""Unicode fonts, frames, collections and symbol vaults for Bloomora."""

DESIGNS_PER_PAGE = 8

# ----------------------------------------------------------------------------
# Fonts
# ----------------------------------------------------------------------------


def _alphabet_style(
    name: str,
    upper_start: int,
    lower_start: int,
    overrides: dict[str, int] | None = None,
) -> tuple[str, dict[str, str]]:
    overrides = overrides or {}
    mapping = {}
    for index in range(26):
        upper = chr(ord("A") + index)
        lower = chr(ord("a") + index)
        mapping[upper] = chr(overrides.get(upper, upper_start + index))
        mapping[lower] = chr(overrides.get(lower, lower_start + index))
    return name, mapping


def _string_style(
    name: str, upper: str, lower: str | None = None
) -> tuple[str, dict[str, str]]:
    """Build a style from 26-letter strings (lower defaults to upper)."""
    lower = upper if lower is None else lower
    if len(upper) != 26 or len(lower) != 26:
        raise ValueError(f"{name}: alphabets must have 26 letters")
    mapping = {}
    for index in range(26):
        mapping[chr(ord("A") + index)] = upper[index]
        mapping[chr(ord("a") + index)] = lower[index]
    return name, mapping


def _double_struck_style() -> tuple[str, dict[str, str]]:
    upper = {
        "C": 0x2102,
        "H": 0x210D,
        "N": 0x2115,
        "P": 0x2119,
        "Q": 0x211A,
        "R": 0x211D,
        "Z": 0x2124,
    }
    mapping = {}
    for index in range(26):
        letter = chr(ord("A") + index)
        mapping[letter] = chr(upper.get(letter, 0x1D538 + index))
        mapping[chr(ord("a") + index)] = chr(0x1D552 + index)
    return "Double-struck", mapping


def _offset_style(
    name: str, upper_start: int, lower_start: int
) -> tuple[str, dict[str, str]]:
    mapping = {}
    for index in range(26):
        mapping[chr(ord("A") + index)] = chr(upper_start + index)
        mapping[chr(ord("a") + index)] = chr(lower_start + index)
    return name, mapping


_SCRIPT_OVERRIDES = {
    "B": 0x212C,
    "E": 0x2130,
    "F": 0x2131,
    "H": 0x210B,
    "I": 0x2110,
    "L": 0x2112,
    "M": 0x2133,
    "R": 0x211B,
    "e": 0x212F,
    "g": 0x210A,
    "o": 0x2134,
}

FONT_STYLES = [
    _alphabet_style("Bold", 0x1D400, 0x1D41A),
    _alphabet_style("Italic", 0x1D434, 0x1D44E, {"h": 0x210E}),
    _alphabet_style("Bold italic", 0x1D468, 0x1D482),
    _alphabet_style("Script", 0x1D49C, 0x1D4B6, _SCRIPT_OVERRIDES),
    _alphabet_style("Bold script", 0x1D4D0, 0x1D4EA),
    _alphabet_style(
        "Fraktur",
        0x1D504,
        0x1D51E,
        {"C": 0x212D, "H": 0x210C, "I": 0x2111, "R": 0x211C, "Z": 0x2128},
    ),
    _alphabet_style("Bold fraktur", 0x1D56C, 0x1D586),
    _double_struck_style(),
    _alphabet_style("Sans serif", 0x1D5A0, 0x1D5BA),
    _alphabet_style("Sans bold", 0x1D5D4, 0x1D5EE),
    _alphabet_style("Sans italic", 0x1D608, 0x1D622),
    _alphabet_style("Sans bold italic", 0x1D63C, 0x1D656),
    _alphabet_style("Monospace", 0x1D670, 0x1D68A),
    _offset_style("Circled", 0x24B6, 0x24D0),
    # --- new in the premium edition -------------------------------------
    _string_style(
        "Small caps",
        "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ",
    ),
    _offset_style("Fullwidth", 0xFF21, 0xFF41),
    _string_style(
        "Runic mix",
        "ᗩᗷᑕᗪᗴᖴᘜᕼIᒍKᒪᗰᑎOᑭᑫᖇᔕTᑌᐯᗯ᙭ᖻᘔ",
    ),
    _string_style(
        "Superscript",
        "ᴬᴮᶜᴰᴱᶠᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᑫᴿˢᵀᵁⱽᵂˣʸᶻ",
        "ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖᑫʳˢᵗᵘᵛʷˣʸᶻ",
    ),
    _offset_style("Squared", 0x1F130, 0x1F130),
    _offset_style("Negative squared", 0x1F170, 0x1F170),
    _offset_style("Negative circled", 0x1F150, 0x1F150),
    _offset_style("Parenthesized", 0x1F110, 0x249C),
    _string_style(
        "Greek luxe",
        "ΛβCDΣFGΉΙJΚLϺЛΘPϘЯSΓՑVШЖ૪Z",
        "λβ¢∂εƒɡнιʝκℓмηøρϙяѕтυνωχуz",
    ),
    _string_style(
        "Cherokee royal",
        "ᎪᏰᏟᎠᎬᏆᏀᎻᏆᏠᏦᏞᎷᏁᎾᏢᏳᏒᏕᎢᏬᏉᏇᏌᎩᏃ",
        "ᎪᏰᏟᎠᎬᏆᏀᎻᏆᏠᏦᏞᎷᏁᎾᏢᏳᏒᏕᎢᏬᏉᏇᏌᎩᏃ",
    ),
    ("Elegant mix", {
        **{k: v for k, v in _alphabet_style("x", 0x1D49C, 0x1D4B6, _SCRIPT_OVERRIDES)[1].items() if k.isupper()},
        **{k: v for k, v in _alphabet_style("x", 0x1D4D0, 0x1D4EA)[1].items() if k.islower()},
    }),
]

# Combining-mark styles: every letter carries an extra mark, so a glyph is
# more than one code point. They are used in the Stylish Name Studio only.
_COMBINING_MARKS = [
    ("Starry bold script", 0x1D4D0, 0x1D4EA, "͙"),
    ("Crossed sans bold", 0x1D5D4, 0x1D5EE, "͓"),
    ("Underlined bold", 0x1D400, 0x1D41A, "̲"),
    ("Double underline", 0x1D5A0, 0x1D5BA, "̳"),
    ("Strikethrough", 0x1D5D4, 0x1D5EE, "̶"),
    ("Wavy fraktur", 0x1D56C, 0x1D586, "̃"),
    ("Dotted mono", 0x1D670, 0x1D68A, "̣"),
    ("Slashed italic", 0x1D468, 0x1D482, "̸"),
]


def _combining_style(
    name: str, upper_start: int, lower_start: int, mark: str
) -> tuple[str, dict[str, str]]:
    _, base = _offset_style(name, upper_start, lower_start)
    return name, {key: glyph + mark for key, glyph in base.items()}


EFFECT_STYLES = [
    _combining_style(*spec) for spec in _COMBINING_MARKS
]



class Style(dict):
    """Letter mapping plus optional layout rules (joiners, wrapping, ...)."""

    def __init__(
        self,
        mapping,
        *,
        join: str = "",
        reverse: bool = False,
        alt: bool = False,
        initial=None,
        wrap: tuple[str, str] = ("", ""),
    ):
        super().__init__(mapping)
        self.join = join
        self.reverse = reverse
        self.alt = alt
        self.initial = initial
        self.wrap = wrap


_BASE = dict(FONT_STYLES)


def _plain_upper() -> dict[str, str]:
    mapping = {}
    for index in range(26):
        mapping[chr(ord("A") + index)] = chr(ord("A") + index)
        mapping[chr(ord("a") + index)] = chr(ord("A") + index)
    return mapping


def _mark_style(name: str, base: str, mark: str) -> tuple[str, Style]:
    return name, Style({k: v + mark for k, v in _BASE[base].items()})


def _derived(name: str, base: str, **rules) -> tuple[str, Style]:
    return name, Style(_BASE[base], **rules)


_UPSIDE_UPPER = "∀ᗺƆᗡƎℲ⅁HIſ⋊˥WNOԀΌᴚS⊥∩ΛMX⅄Z"
_UPSIDE_LOWER = "ɐqɔpǝɟƃɥᴉɾʞlɯuodbɹsʇnʌʍxʎz"
_STROKE_UPPER = "ȺɃȻĐɆƑǤĦƗɈҞŁӍƝØⱣɊɌȘŦɄѴŴӾɎƵ"
_STROKE_LOWER = "ⱥƀȼđɇƒǥħɨɉҟłӎɲøᵽɋɍșŧʉѵŵӿɏƶ"
_SPACED_SEP = " "

_UNUSUAL_NAMES = [
    _string_style("Upside down", _UPSIDE_UPPER, _UPSIDE_LOWER),
    _string_style("Stroke luxe", _STROKE_UPPER, _STROKE_LOWER),
]
_UNUSUAL_NAMES[0] = (
    _UNUSUAL_NAMES[0][0],
    Style(_UNUSUAL_NAMES[0][1], reverse=True),
)

# 1) Letters joined by an ornament: B♡l♡o♡o♡m
LINK_STYLES = [
    _derived("Heart link", "Bold script", join="♡"),
    _derived("Star link", "Script", join="✧"),
    _derived("Dot link", "Sans bold", join="•"),
    _derived("Spark link", "Double-struck", join="⋆"),
    _derived("Flower link", "Bold fraktur", join="❀"),
    _derived("Diamond link", "Bold", join="◈"),
    _derived("Moon link", "Fraktur", join="☾"),
    _derived("Crown link", "Bold italic", join="♛"),
    _derived("Tie link", "Bold script", join="\u035c"),
    _derived("Arc link", "Sans serif", join="\u0361"),
    _derived("Bolt link", "Monospace", join="ϟ"),
    _derived("Cross link", "Small caps", join="✞"),
]

# 2) Aesthetic spacing, alternating case and mixed-case luxury
LAYOUT_STYLES = [
    ("Vaporwave", Style(_BASE["Fullwidth"], join=_SPACED_SEP)),
    ("Spaced caps", Style(_plain_upper(), join=_SPACED_SEP)),
    _derived("Spaced script", "Bold script", join=_SPACED_SEP),
    _derived("Alt script", "Bold script", alt=True),
    _derived("Alt fraktur", "Bold fraktur", alt=True),
    _derived("Alt sans", "Sans bold", alt=True),
    _derived("Alt mono", "Monospace", alt=True),
    (
        "Initial script caps",
        Style(_BASE["Small caps"], initial=_BASE["Bold script"]),
    ),
    (
        "Initial fraktur caps",
        Style(_BASE["Small caps"], initial=_BASE["Bold fraktur"]),
    ),
    (
        "Initial double caps",
        Style(_BASE["Small caps"], initial=_BASE["Double-struck"]),
    ),
    (
        "Initial bold elegance",
        Style(_BASE["Elegant mix"], initial=_BASE["Bold fraktur"]),
    ),
    (
        "Initial royal script",
        Style(_BASE["Script"], initial=_BASE["Bold script"]),
    ),
]

# 3) Whole-word wrappers: ✧Sovereign✧ ✧Aurelia✧
WRAP_STYLES = [
    _derived("Aura ✧", "Bold script", wrap=("✧", "✧")),
    _derived("Aura ♡", "Elegant mix", wrap=("♡", "♡")),
    _derived("Aura ⟡", "Bold fraktur", wrap=("⟡", "⟡")),
    _derived("Aura moon", "Script", wrap=("☾", "☽")),
    _derived("Aura bracket", "Bold", wrap=("『", "』")),
    _derived("Aura crown", "Bold italic", wrap=("♛", "♛")),
    _derived("Aura flower", "Fraktur", wrap=("❀", "❀")),
    _derived("Aura spark", "Double-struck", wrap=("✦", "✦")),
]

# 4) Extra combining marks
MARK_STYLES = [
    _mark_style("Acute luxe", "Sans serif", "\u0301"),
    _mark_style("Umlaut luxe", "Sans serif", "\u0308"),
    _mark_style("Halo ring", "Bold script", "\u030a"),
    _mark_style("Overlined bold", "Bold", "\u0305"),
    _mark_style("Haunted", "Bold fraktur", "\u0489"),
    _mark_style("Ringed sans", "Sans bold", "\u20dd"),
    _mark_style("Diamond sans", "Sans serif", "\u20df"),
    _mark_style("Under-ring", "Monospace", "\u0325"),
    _mark_style("Crossed above", "Bold italic", "\u033d"),
    _mark_style("Asterisk above", "Script", "\u20f0"),
    _mark_style("Plus below", "Sans bold", "\u031f"),
    _mark_style("Arrow above", "Bold", "\u20d7"),
]

# Premium name fonts: elegant looks that stay readable on a whole name.
_NAME_EXTRA = [
    _derived("Initial script caps", "Small caps", initial=_BASE["Bold script"]),
    _derived("Initial fraktur caps", "Small caps", initial=_BASE["Bold fraktur"]),
    _derived("Initial double caps", "Small caps", initial=_BASE["Double-struck"]),
    ("Initial bold elegance", LAYOUT_STYLES[10][1]),
    ("Initial royal script", LAYOUT_STYLES[11][1]),
    _UNUSUAL_NAMES[1],
    MARK_STYLES[0],
    MARK_STYLES[1],
]

ALL_STYLES = (
    FONT_STYLES
    + EFFECT_STYLES
    + _UNUSUAL_NAMES
    + LINK_STYLES
    + LAYOUT_STYLES
    + WRAP_STYLES
    + MARK_STYLES
)

# Fonts that stay elegant and readable on a full name. These feed the
# Premium Name Boutique, where every name gets a different one.
_NAME_FONT_EXCLUDE = {
    "Squared",
    "Negative squared",
    "Negative circled",
    "Parenthesized",
    "Superscript",
    "Fullwidth",
    "Circled",
    "Runic mix",
    "Greek luxe",
    "Cherokee royal",
}
NAME_FONTS = [
    (name, mapping)
    for name, mapping in FONT_STYLES
    if name not in _NAME_FONT_EXCLUDE
] + _NAME_EXTRA

# ----------------------------------------------------------------------------
# Frames, grouped into themed collections (the "sections")
# ----------------------------------------------------------------------------

THEMES: dict[str, dict] = {
    "royal": {
        "label": "👑 Royal Court",
        "frames": [
            ("꧁༺ 👑 ", " 👑 ༻꧂"),
            ("♛『 ", " 』♛"),
            ("༺♕ ", " ♕༻"),
            ("◤ ", " ◥"),
            ("♔ ", " ♔"),
            ("👑 • ", " • 👑"),
            ("⚜️ ❖ ", " ❖ ⚜️"),
            ("🏰 ✦ ", " ✦ 🏰"),
            ("♚✧ ", " ✧♚"),
            ("【👑】 ", " 【👑】"),
            ("🦁 ♛ ", " ♛ 🦁"),
            ("🏆 ⚜ ", " ⚜ 🏆"),
        ],
    },
    "gems": {
        "label": "💎 Gem & Jewel",
        "frames": [
            ("💎 ⟡ ", " ⟡ 💎"),
            ("✦『💎 ", " 💎』✦"),
            ("◈ ", " ◈"),
            ("❖ ✧ ", " ✧ ❖"),
            ("⟦💍 ", " 💍⟧"),
            ("✧⋆｡ ", " ｡⋆✧"),
            ("🪙 ◆ ", " ◆ 🪙"),
            ("꧁💎꧂ ", " ꧁💎꧂"),
            ("⟐ ", " ⟐"),
            ("🔹 ◇ ", " ◇ 🔹"),
        ],
    },
    "celestial": {
        "label": "🌙 Celestial Sky",
        "frames": [
            ("𓆩☾𓆪 ", " 𓆩☽𓆪"),
            ("✧･ﾟ: ", " :･ﾟ✧"),
            ("☾⋆ ", " ⋆☽"),
            ("🌙 ✦ ", " ✦ 🌙"),
            ("⋆｡°✩ ", " ✩°｡⋆"),
            ("🪐 • ", " • 🪐"),
            ("✮ ⋆ ", " ⋆ ✮"),
            ("☄️ ", " ☄️"),
            ("🌌 ✧ ", " ✧ 🌌"),
            ("⭒ ❃ ", " ❃ ⭒"),
        ],
    },
    "noir": {
        "label": "🖤 Noir Gothic",
        "frames": [
            ("꧁༺ 🖤 ", " 🖤 ༻꧂"),
            ("🦇⛧ ", " ⛧🦇"),
            ("『🕸️ ", " 🕸️』"),
            ("༺🌑 ", " 🌑༻"),
            ("☠︎︎⛓️ ", " ⛓️☠︎︎"),
            ("𖤐⟡ ", " ⟡𖤐"),
            ("⛧ ", " ⛧"),
            ("🥀 ✦ ", " ✦ 🥀"),
            ("🕯️ • ", " • 🕯️"),
            ("† ⛓ ", " ⛓ †"),
        ],
    },
    "floral": {
        "label": "🌹 Floral Luxe",
        "frames": [
            ("🌹 ✧ ", " ✧ 🌹"),
            ("❀ ", " ❀"),
            ("✿⋆ ", " ⋆✿"),
            ("🪷 • ", " • 🪷"),
            ("❁ ༄ ", " ༄ ❁"),
            ("🌸 ⟡ ", " ⟡ 🌸"),
            ("⚘ ", " ⚘"),
            ("꧁🌺꧂ ", " ꧁🌺꧂"),
            ("🪻 ✦ ", " ✦ 🪻"),
            ("❃ ❋ ", " ❋ ❃"),
        ],
    },
    "fierce": {
        "label": "🔥 Fierce Alpha",
        "frames": [
            ("亗⚡ ", " ⚡亗"),
            ("🔥 ⚔ ", " ⚔ 🔥"),
            ("⚔️ ", " ⚔️"),
            ("彡 ", " 彡"),
            ("🐉 ✦ ", " ✦ 🐉"),
            ("▄︻デ ", " ══━一"),
            ("⚡ ☬ ", " ☬ ⚡"),
            ("【🦅】 ", " 【🦅】"),
            ("🐅 • ", " • 🐅"),
            ("☬ ", " ☬"),
        ],
    },
    "soft": {
        "label": "🎀 Soft Aesthetic",
        "frames": [
            ("♡̷̷⋆ ", " ⋆♡̷̷"),
            ("🎀 ✧ ", " ✧ 🎀"),
            ("🦋 • ", " • 🦋"),
            ("ღ ", " ღ"),
            ("🧸 ♡ ", " ♡ 🧸"),
            ("☁️ ⋆ ", " ⋆ ☁️"),
            ("🍓 ˖ ", " ˖ 🍓"),
            ("꒰ ", " ꒱"),
            ("💗 ✧ ", " ✧ 💗"),
            ("🌷 ₊˚ ", " ˚₊ 🌷"),
        ],
    },
    "mystic": {
        "label": "🔮 Mystic Magic",
        "frames": [
            ("🔮 ✧ ", " ✧ 🔮"),
            ("🪄 ✦ ", " ✦ 🪄"),
            ("🗝️ • ", " • 🗝️"),
            ("🧿 ", " 🧿"),
            ("✦『🔮 ", " 🔮』✦"),
            ("🦉 ⋆ ", " ⋆ 🦉"),
            ("☯ ", " ☯"),
            ("🧙 ✧ ", " ✧ 🧙"),
            ("࿐ ", " ࿐"),
            ("🕯️ ✦ ", " ✦ 🕯️"),
        ],
    },
    "divine": {
        "label": "🪽 Divine Angel",
        "frames": [
            ("🪽 ✧ ", " ✧ 🪽"),
            ("😇 • ", " • 😇"),
            ("☩ ", " ☩"),
            ("🕊️ ⋆ ", " ⋆ 🕊️"),
            ("༒ ", " ༒"),
            ("⚝ ✧ ", " ✧ ⚝"),
            ("☁️ 🪽 ", " 🪽 ☁️"),
            ("✨ ⟡ ", " ⟡ ✨"),
            ("⛩️ ", " ⛩️"),
            ("𓂀 ", " 𓂀"),
        ],
    },
    "prestige": {
        "label": "🥂 Prestige Life",
        "frames": [
            ("🥂 • ", " • 🥂"),
            ("🍾 ✦ ", " ✦ 🍾"),
            ("👠 ⋆ ", " ⋆ 👠"),
            ("🛍️ ◆ ", " ◆ 🛍️"),
            ("💄 ✧ ", " ✧ 💄"),
            ("🪞 • ", " • 🪞"),
            ("✈️ ⟡ ", " ⟡ ✈️"),
            ("🕰️ ❖ ", " ❖ 🕰️"),
            ("🍷 ✦ ", " ✦ 🍷"),
            ("🌃 ⋆ ", " ⋆ 🌃"),
        ],
    },
    "nature": {
        "label": "🌊 Nature Spirit",
        "frames": [
            ("🌊 ⋆ ", " ⋆ 🌊"),
            ("🍃 • ", " • 🍃"),
            ("🏔️ ✧ ", " ✧ 🏔️"),
            ("🔥 ⟡ ", " ⟡ 🔥"),
            ("🌿 ❁ ", " ❁ 🌿"),
            ("⛈️ ", " ⛈️"),
            ("🌴 ✦ ", " ✦ 🌴"),
            ("❄️ ⋆ ", " ⋆ ❄️"),
            ("🌅 • ", " • 🌅"),
            ("🍂 ✧ ", " ✧ 🍂"),
        ],
    },
    "desi": {
        "label": "🪔 Desi Shaan",
        "frames": [
            ("🪔 ✦ ", " ✦ 🪔"),
            ("🦚 ⟡ ", " ⟡ 🦚"),
            ("🐘 ✧ ", " ✧ 🐘"),
            ("🕌 ⋆ ", " ⋆ 🕌"),
            ("꧁🪷꧂ ", " ꧁🪷꧂"),
            ("🌼 ༄ ", " ༄ 🌼"),
            ("🔱 • ", " • 🔱"),
            ("🏯 ❖ ", " ❖ 🏯"),
            ("ॐ ✦ ", " ✦ ॐ"),
            ("🎶 ♬ ", " ♬ 🎶"),
        ],
    },
}

THEMES.update(
    {
        "cyber": {
            "label": "⚡ Neon Cyber",
            "frames": [
                ("▌│█║▌║▌ ", " ║▌║▌║█│▌"),
                ("【⚡】 ", " 【⚡】"),
                ("◢◤ ", " ◥◣"),
                ("▓▒░ ", " ░▒▓"),
                ("⟦ ", " ⟧"),
                ("≪ ", " ≫"),
                ("🎮 ◆ ", " ◆ 🎮"),
                ("🤖 ⚙ ", " ⚙ 🤖"),
                ("⌬ ", " ⌬"),
                ("💠 ", " 💠"),
            ],
        },
        "anime": {
            "label": "⛩️ Anime Legend",
            "frames": [
                ("⛩️ 彡 ", " 彡 ⛩️"),
                ("🌸 ⸝⸝ ", " ⸝⸝ 🌸"),
                ("★彡 ", " 彡★"),
                ("⚔ ᛫ ", " ᛫ ⚔"),
                ("🍥 ", " 🍥"),
                ("☆ミ ", " ミ☆"),
                ("◥꧁ ", " ꧂◤"),
                ("🎴 • ", " • 🎴"),
                ("🐾 ", " 🐾"),
                ("˚ʚ ", " ɞ˚"),
            ],
        },
        "glam": {
            "label": "💋 Glam Icon",
            "frames": [
                ("✨ ", " ✨"),
                ("💖 ✦ ", " ✦ 💖"),
                ("🪩 ", " 🪩"),
                ("💋 ⋆ ", " ⋆ 💋"),
                ("⭐ ⟡ ", " ⟡ ⭐"),
                ("🦄 ✧ ", " ✧ 🦄"),
                ("🍒 • ", " • 🍒"),
                ("🌈 ✦ ", " ✦ 🌈"),
                ("💅 ", " 💅"),
                ("📀 ⋆ ", " ⋆ 📀"),
            ],
        },
        "lines": {
            "label": "✒️ Signature Lines",
            "frames": [
                ("━━━ ", " ━━━"),
                ("╭──── ", " ────╮"),
                ("═══ 《 ", " 》 ═══"),
                ("╰┈➤ ", " ➤┈╯"),
                ("▬▬ ◈ ", " ◈ ▬▬"),
                ("┏━ ", " ━┓"),
                ("╔═ ", " ═╗"),
                ("— ✦ — ", " — ✦ —"),
                ("≋≋ ", " ≋≋"),
                ("⊹ ˖ ", " ˖ ⊹"),
            ],
        },
        "vintage": {
            "label": "📜 Vintage Heirloom",
            "frames": [
                ("❦ ", " ❦"),
                ("☙ ", " ❧"),
                ("⁜ ", " ⁜"),
                ("🕰️ ❧ ", " ☙ 🕰️"),
                ("📜 ", " 📜"),
                ("🗝️ ❦ ", " ❦ 🗝️"),
                ("⚱️ ", " ⚱️"),
                ("🏺 • ", " • 🏺"),
                ("♕ ❧ ", " ☙ ♕"),
                ("⁂ ", " ⁂"),
            ],
        },
    }
)

# Flat list of every frame; the first entry is "no frame".
DECORATIONS = [("", "")] + [
    frame for theme in THEMES.values() for frame in theme["frames"]
]

PLAIN_KEY = "plain"
COLLECTION_ORDER = list(THEMES) + [PLAIN_KEY]


def collection_label(key: str) -> str:
    if key == PLAIN_KEY:
        return "🔠 Pure Fonts"
    return THEMES[key]["label"]


# ----------------------------------------------------------------------------
# Generators
# ----------------------------------------------------------------------------


def _alternate_case(word: str) -> str:
    out = []
    letter_index = 0
    for character in word:
        if character.isalpha():
            out.append(
                character.upper() if letter_index % 2 == 0 else character.lower()
            )
            letter_index += 1
        else:
            out.append(character)
    return "".join(out)


def stylize_name(name: str, mapping: dict[str, str]) -> str:
    join = getattr(mapping, "join", "")
    reverse = getattr(mapping, "reverse", False)
    alt = getattr(mapping, "alt", False)
    initial = getattr(mapping, "initial", None)
    pre, post = getattr(mapping, "wrap", ("", ""))

    words = []
    for word in name.split(" "):
        if alt:
            word = _alternate_case(word)
        glyphs = []
        for position, character in enumerate(word):
            source = initial if (position == 0 and initial) else mapping
            glyphs.append(source.get(character, character))
        words.append(f"{pre}{join.join(glyphs)}{post}" if glyphs else "")
    separator = "  " if join == _SPACED_SEP else " "
    result = separator.join(words)
    return result[::-1] if reverse else result


def generate_collection(name: str, key: str) -> list[str]:
    """Every font for one collection, each font wearing a different frame."""
    designs: list[str] = []
    seen: set[str] = set()
    if key == PLAIN_KEY:
        frames = [("", "")]
    else:
        frames = THEMES[key]["frames"]
    for font_index, (_, mapping) in enumerate(ALL_STYLES):
        prefix, suffix = frames[font_index % len(frames)]
        design = f"{prefix}{stylize_name(name, mapping)}{suffix}"
        if design not in seen:
            seen.add(design)
            designs.append(design)
    return designs


def generate_designs(name: str) -> list[str]:
    """Return every unique design (all collections) for a name."""
    designs: list[str] = []
    seen: set[str] = set()
    for key in COLLECTION_ORDER:
        for design in generate_collection(name, key):
            if design not in seen:
                seen.add(design)
                designs.append(design)
    return designs


def get_design_page(designs: list[str], page: int) -> list[str]:
    if page < 0:
        return []
    start = page * DESIGNS_PER_PAGE
    return designs[start : start + DESIGNS_PER_PAGE]


def page_count(total: int, per_page: int = DESIGNS_PER_PAGE) -> int:
    return max(1, (total + per_page - 1) // per_page)


_ROYAL_FONT_ORDER = [
    "Bold script",
    "Bold fraktur",
    "Elegant mix",
    "Small caps",
    "Bold italic",
    "Double-struck",
    "Script",
    "Cherokee royal",
    "Fraktur",
    "Sans bold italic",
    "Greek luxe",
    "Bold",
]


def get_royal_designs(name: str) -> list[str]:
    """Twelve royal frames, each in a different premium font."""
    fonts = dict(FONT_STYLES)
    frames = THEMES["royal"]["frames"]
    designs = []
    for (prefix, suffix), font_name in zip(frames, _ROYAL_FONT_ORDER):
        designs.append(f"{prefix}{stylize_name(name, fonts[font_name])}{suffix}")
    return designs


# ----------------------------------------------------------------------------
# Symbol vault (sections)
# ----------------------------------------------------------------------------

SYMBOL_SECTIONS: list[tuple[str, list[str]]] = [
    (
        "✦ Stars & Sparkle",
        "✧ ✦ ✩ ✪ ✫ ✬ ✭ ✮ ✯ ✰ ★ ☆ ⚝ ⭒ ⭑ ⟡ ⟢ ⟣ ⋆ ✴ ✵ ✶ ✷ ✸ ✹ ❂ ✺ ✻ ✼ "
        "✨ 🌟 💫 ⭐ 🌠".split(),
    ),
    (
        "♡ Hearts & Love",
        "♡ ♥ ღ ❥ ❣ ❦ ❧ დ ꨄ ෆ ♡⃝ ❤️ 🧡 💛 💚 💙 💜 🖤 🤍 🤎 💖 💗 💓 💞 💝 💘 💕 "
        "💌 🫶 🩷 🩵".split(),
    ),
    (
        "👑 Royal & Power",
        "♛ ♕ ♔ ♚ ♜ ♞ ♝ ♟ 👑 🏰 ⚜ ⚜️ 🛡️ ⚔ 🗡️ 🦁 🦅 🏛️ 🔱 ♖ ♗ ♘ ♙ ♦ ♢ ♠ ♣ "
        "♤ ♧ 💍 🎖️ 🏆 🪙 💰".split(),
    ),
    (
        "🌸 Floral Garden",
        "❀ ✿ ❁ ❃ ❋ ✾ ✽ ⚘ ❊ ❉ ✤ ✥ 🌸 🌺 🌹 🌷 🪷 🪻 🌼 🌻 💐 🥀 🌿 🍃 🍀 🌱 "
        "🍂 🍁 🌾".split(),
    ),
    (
        "🌙 Celestial Sky",
        "☾ ☽ ☼ ☀ ☁ ☂ ☄ ☇ ☈ ☯ 🌑 🌒 🌓 🌔 🌕 🌖 🌗 🌘 🌙 🌚 🌛 🌜 🪐 🌌 ☄️ ⚡ ❄ "
        "❅ ❆ 🌈 ☃ ⛄".split(),
    ),
    (
        "🖤 Dark & Gothic",
        "⛧ ⛥ ☠ ☣ ☢ ⚰ ⚱ ⛓ † ‡ ☩ ✞ ✟ 🦇 🕸️ 🕷️ 🕯️ 🗝️ 🔮 🧿 🪦 🐈‍⬛ 🐺 🦂 🐍 💀 "
        "👁️ ⚖ 𖤐 𖤍".split(),
    ),
    (
        "〖 Brackets & Frames",
        "༺ ༻ ꧁ ꧂ 『 』 「 」 【 】 〔 〕 〈 〉 《 》 〘 〙 〚 〛 ⟦ ⟧ ⟨ ⟩ ⟪ ⟫ ❨ ❩ ❪ ❫ "
        "❴ ❵ ❲ ❳ ⦅ ⦆ ◤ ◥ ◣ ◢ ╰ ╯ ╭ ╮ ꒰ ꒱".split(),
    ),
    (
        "💎 Luxe & Shapes",
        "◈ ◆ ◇ ❖ ⟐ ⬖ ⬗ ⬘ ⬙ ⬥ ⬦ ⬧ ⬨ ◊ ⌘ ✠ ✢ ✣ ❈ ❇ ✱ ✲ ✳ ☬ ☸ ☘ 💎 🔹 "
        "💠".split(),
    ),
    (
        "🈶 Eastern & Mystic",
        "亗 ࿐ 彡 乂 么 々 〆 ツ シ メ 卍 ༒ ༄ ꕥ ۞ ۩ ᭄ 𓂀 𓆩 𓆪 𓃠 𓅓 ॐ 🪔 🕌 ⛩️ 🏯 "
        "🗼".split(),
    ),
    (
        "🎶 Music & Party",
        "♩ ♪ ♫ ♬ ♭ ♮ ♯ 🎵 🎶 🎧 🎤 🎼 🪩 🎭 🎨 🎬 ✈️ 🚀 🛸 🏝️ 🌃 🌉".split(),
    ),
    (
        "🦋 Spirit Animals",
        "🦋 🦢 🕊️ 🦚 🦜 🦉 🦊 🐉 🐅 🦄 🪽 🐈 🐆 🦌 🐘 🦈 🐬 🐋 🪼 🐝 🐞 🐎".split(),
    ),
    (
        "🥂 Glam Emoji Mix",
        "🪄 🎀 🧸 🍓 🍒 🍷 🥂 🍾 💄 👗 👠 👜 🛍️ 💋 🪞 🕰️ 🧬 🏵️ 🎗️ 🪬".split(),
    ),
]


def get_symbol_section(index: int) -> tuple[str, list[str]]:
    title, symbols = SYMBOL_SECTIONS[index]
    return title, list(dict.fromkeys(symbols))


def get_symbol_pack() -> str:
    seen = dict.fromkeys(
        symbol for _, symbols in SYMBOL_SECTIONS for symbol in symbols
    )
    return " ".join(seen)
