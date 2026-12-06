import asyncio
import logging
import os
import random
from html import escape

from dotenv import load_dotenv
from telegram import (
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
    CopyTextButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    InlineQueryHandler,
    MessageHandler,
    TypeHandler,
    filters,
)

import cards
import users
from broadcast import run_broadcast
from names import CATEGORIES, NAME_DESIGNS, NICKNAMES, get_category
from strings import DIVIDER, tr
from styles import (
    COLLECTION_ORDER,
    DESIGNS_PER_PAGE,
    SYMBOL_SECTIONS,
    collection_label,
    generate_collection,
    generate_designs,
    get_design_page,
    get_royal_designs,
    get_symbol_pack,
    get_symbol_section,
    page_count,
)
from vaults import VAULTS, generate_usernames

logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

HTML = ParseMode.HTML
MAX_NAME_LENGTH = 32
DESIGN_TOTAL = (len(generate_designs("Bloomora")) // 100) * 100
SYMBOL_TOTAL = len(get_symbol_pack().split())

SYMBOLS_PER_PAGE = 32
SYMBOLS_PER_ROW = 4
LIST_ITEMS_PER_PAGE = 8
INLINE_RESULTS = 50


# ----------------------------------------------------------------------------
# Admin / language helpers
# ----------------------------------------------------------------------------


def admin_ids() -> set[int]:
    """Telegram user ids allowed to broadcast (ADMIN_IDS=1,2 in .env)."""
    ids = set()
    for part in os.getenv("ADMIN_IDS", "").replace(";", ",").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            ids.add(int(part))
    return ids


def is_admin(update: Update) -> bool:
    user = update.effective_user
    return bool(user) and user.id in admin_ids()


def lang_of(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    cached = context.user_data.get("lang")
    if cached:
        return cached
    user = update.effective_user
    language = users.get_language(user.id) if user else "en"
    context.user_data["lang"] = language
    return language


def bot_username(context: ContextTypes.DEFAULT_TYPE) -> str:
    return getattr(context.bot, "username", None) or "Bloomora_bot"


def T(update: Update, context: ContextTypes.DEFAULT_TYPE, key: str, **values) -> str:
    values.setdefault("bot", bot_username(context))
    return tr(lang_of(update, context), key, **values)


def current_name(context: ContextTypes.DEFAULT_TYPE) -> str | None:
    return context.user_data.get("name")


def save_mode_on(context: ContextTypes.DEFAULT_TYPE) -> bool:
    return bool(context.user_data.get("save_mode"))


# ----------------------------------------------------------------------------
# Keyboards and small builders
# ----------------------------------------------------------------------------


def menu_text(lang: str) -> str:
    stats = tr(
        lang,
        "menu_stats",
        collections=len(COLLECTION_ORDER),
        designs=DESIGN_TOTAL,
        names=len(NICKNAMES),
        sections=len(CATEGORIES),
        symbols=SYMBOL_TOTAL,
    )
    return (
        "✦ <b>𝓑𝓵𝓸𝓸𝓶𝓸𝓻𝓪</b> ✦  <b>Name Studio</b>\n"
        f"{DIVIDER}\n"
        f"<i>{tr(lang, 'tagline')}</i>\n\n"
        f"{stats}\n\n"
        f"{tr(lang, 'pick_door')}"
    )


def main_menu(lang: str) -> InlineKeyboardMarkup:
    def button(key: str, data: str) -> InlineKeyboardButton:
        return InlineKeyboardButton(tr(lang, key), callback_data=data)

    return InlineKeyboardMarkup(
        [
            [button("btn_studio", "menu:studio")],
            [button("btn_boutique", "menu:boutique")],
            [button("btn_royal", "menu:royal"), button("btn_symbols", "menu:symbols")],
            [button("btn_kaomoji", "vt:kao:0"), button("btn_cute", "vt:cute:0")],
            [button("btn_bio", "vt:bio:0"), button("btn_dividers", "vt:div:0")],
            [button("btn_usernames", "menu:username"), button("btn_card", "menu:card")],
            [button("btn_saved", "fv:0"), button("btn_surprise", "menu:random")],
            [
                button("btn_help", "menu:help"),
                button("btn_about", "menu:about"),
                button("btn_language", "lang:toggle"),
            ],
        ]
    )


def home_button(lang: str = "en") -> list[InlineKeyboardButton]:
    return [InlineKeyboardButton(tr(lang, "btn_home"), callback_data="menu:home")]


def copy_button(label: str, text: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(label, copy_text=CopyTextButton(text=text))


def item_button(
    context: ContextTypes.DEFAULT_TYPE, label: str, text: str, save_callback: str
) -> InlineKeyboardButton:
    """Copy button normally; in Save mode the same button saves the item."""
    if save_mode_on(context):
        return InlineKeyboardButton(f"⭐ {label}", callback_data=save_callback)
    return copy_button(label, text)


def save_toggle_row(
    update: Update, context: ContextTypes.DEFAULT_TYPE, here: str
) -> list[InlineKeyboardButton]:
    key = "save_mode_on" if save_mode_on(context) else "save_mode_off"
    return [InlineKeyboardButton(T(update, context, key), callback_data=f"sm:{here}")]


def save_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    if save_mode_on(context):
        return "\n\n" + T(update, context, "save_mode_note")
    return ""


def pair_rows(buttons: list[InlineKeyboardButton]) -> list[list[InlineKeyboardButton]]:
    return [buttons[index : index + 2] for index in range(0, len(buttons), 2)]


def nav_row(prefix: str, page: int, pages: int) -> list[InlineKeyboardButton]:
    navigation = []
    if page > 0:
        navigation.append(InlineKeyboardButton("«", callback_data=f"{prefix}:0"))
        navigation.append(
            InlineKeyboardButton("‹ Prev", callback_data=f"{prefix}:{page - 1}")
        )
    navigation.append(
        InlineKeyboardButton(f"· {page + 1}/{pages} ·", callback_data="noop")
    )
    if page + 1 < pages:
        navigation.append(
            InlineKeyboardButton("Next ›", callback_data=f"{prefix}:{page + 1}")
        )
        navigation.append(
            InlineKeyboardButton("»", callback_data=f"{prefix}:{pages - 1}")
        )
    return navigation


# Telegram adds a copy icon inside every copy button, so long labels get cut
# off on phones. When an item is long we also print it in full in the message.
LONG_LABEL = 20


def full_text_list(items: list[str], first_number: int = 1) -> str:
    if not any(len(item) > LONG_LABEL for item in items):
        return ""
    lines = [
        f"<b>{number}.</b> {escape(item)}"
        for number, item in enumerate(items, first_number)
    ]
    return "\n\n" + "\n".join(lines)


async def edit(query, text: str, markup: InlineKeyboardMarkup) -> None:
    message = query.message
    if message is not None and getattr(message, "photo", None):
        # The welcome banner is a photo: text cannot be edited, so replace it.
        try:
            await message.delete()
        except BadRequest:
            pass
        await message.chat.send_message(text, reply_markup=markup, parse_mode=HTML)
        return
    try:
        await query.edit_message_text(text, reply_markup=markup, parse_mode=HTML)
    except BadRequest as error:
        if "not modified" not in str(error).lower():
            raise


# ----------------------------------------------------------------------------
# Start, language, prompts
# ----------------------------------------------------------------------------


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("awaiting_name", None)
    message = update.message
    if not message:
        return
    lang = lang_of(update, context)
    caption, markup = menu_text(lang), main_menu(lang)

    banner = context.application.bot_data.get("banner_file_id")
    path = None if banner else cards.ensure_banner()
    if banner or path:
        try:
            if banner:
                sent = await message.reply_photo(
                    photo=banner, caption=caption, reply_markup=markup, parse_mode=HTML
                )
            else:
                with open(path, "rb") as handle:
                    sent = await message.reply_photo(
                        photo=handle, caption=caption, reply_markup=markup,
                        parse_mode=HTML,
                    )
                if sent.photo:
                    context.application.bot_data["banner_file_id"] = sent.photo[-1].file_id
            return
        except Exception:
            logger.exception("Could not send the banner; sending text instead")
            context.application.bot_data.pop("banner_file_id", None)
    await message.reply_text(caption, reply_markup=markup, parse_mode=HTML)


async def set_language(
    update: Update, context: ContextTypes.DEFAULT_TYPE, language: str
) -> None:
    user = update.effective_user
    if user:
        users.set_language(user.id, language)
    context.user_data["lang"] = language


async def language_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    if not update.message:
        return
    new = "hi" if lang_of(update, context) == "en" else "en"
    await set_language(update, context, new)
    await update.message.reply_text(
        tr(new, "language_set") + "\n\n" + menu_text(new),
        reply_markup=main_menu(new),
        parse_mode=HTML,
    )


async def toggle_language(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    new = "hi" if lang_of(update, context) == "en" else "en"
    await set_language(update, context, new)
    await query.answer(tr(new, "language_set"))
    await edit(query, menu_text(new), main_menu(new))


async def show_name_prompt(
    update: Update, context: ContextTypes.DEFAULT_TYPE, mode: str = "studio"
) -> None:
    context.user_data["awaiting_name"] = mode
    titles = {
        "studio": "🎨 <b>Stylish Studio</b>",
        "royal": "👑 <b>Royal Frames</b>",
        "username": "🆔 <b>Username Ideas</b>",
        "card": "🖼 <b>Name Card</b>",
    }
    body = T(update, context, f"prompt_{mode}", n=len(COLLECTION_ORDER))
    query = update.callback_query
    if query:
        await query.answer()
        await query.message.reply_text(
            f"{titles[mode]}\n{DIVIDER}\n{body}", parse_mode=HTML
        )


# ----------------------------------------------------------------------------
# Stylish Studio
# ----------------------------------------------------------------------------


async def show_collections(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Section picker for the current name."""
    name = current_name(context)
    query = update.callback_query
    if not name:
        if query:
            await query.answer(T(update, context, "send_name_first"), show_alert=True)
        return

    lang = lang_of(update, context)
    buttons = [
        InlineKeyboardButton(collection_label(key), callback_data=f"sec:{key}:0")
        for key in COLLECTION_ORDER
    ]
    rows = pair_rows(buttons)
    rows.append(
        [
            InlineKeyboardButton("👑 Royal Frames", callback_data="royal:current"),
            InlineKeyboardButton(tr(lang, "btn_card"), callback_data="card:pick"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton("💎 Name Boutique", callback_data="menu:boutique"),
            InlineKeyboardButton(tr(lang, "btn_saved"), callback_data="fv:0"),
        ]
    )
    rows.append(home_button(lang))
    text = (
        f"🎨 <b>{tr(lang, 'collections_title')}</b>\n"
        f"{DIVIDER}\n"
        f"{tr(lang, 'your_name')}: <code>{escape(name)}</code>\n\n"
        f"{tr(lang, 'collections_hint')}"
    )
    markup = InlineKeyboardMarkup(rows)
    if query:
        await query.answer()
        await edit(query, text, markup)
    elif update.message:
        await update.message.reply_text(text, reply_markup=markup, parse_mode=HTML)


async def show_section_page(
    update: Update, context: ContextTypes.DEFAULT_TYPE, key: str, page: int
) -> None:
    query = update.callback_query
    name = current_name(context)
    if not query:
        return
    if not name or key not in COLLECTION_ORDER:
        await query.answer(T(update, context, "send_name_first"), show_alert=True)
        return

    lang = lang_of(update, context)
    designs = generate_collection(name, key)
    pages = page_count(len(designs))
    page = min(max(page, 0), pages - 1)
    page_items = get_design_page(designs, page)
    rows = [
        [item_button(context, design, design, f"sv:s:{key}:{page}:{index}")]
        for index, design in enumerate(page_items)
    ]
    rows.append(save_toggle_row(update, context, f"sec:{key}:{page}"))
    rows.append(nav_row(f"sec:{key}", page, pages))

    # Quick hop to the neighbouring collections.
    position = COLLECTION_ORDER.index(key)
    hops = []
    if position > 0:
        previous_key = COLLECTION_ORDER[position - 1]
        hops.append(
            InlineKeyboardButton(
                f"« {collection_label(previous_key)}",
                callback_data=f"sec:{previous_key}:0",
            )
        )
    if position + 1 < len(COLLECTION_ORDER):
        next_key = COLLECTION_ORDER[position + 1]
        hops.append(
            InlineKeyboardButton(
                f"{collection_label(next_key)} »", callback_data=f"sec:{next_key}:0"
            )
        )
    if hops:
        rows.append(hops)
    rows.append(
        [
            InlineKeyboardButton(
                f"🎨 {tr(lang, 'collections_title')}", callback_data="col:home"
            ),
            InlineKeyboardButton("🏠 Menu", callback_data="menu:home"),
        ]
    )

    text = (
        f"<b>{collection_label(key)}</b> · <code>{escape(name)}</code>\n"
        f"{DIVIDER}\n"
        f"<i>{len(designs)} · {tr(lang, 'tap_copy')}</i>"
        + full_text_list(page_items, page * DESIGNS_PER_PAGE + 1)
        + save_note(update, context)
    )
    await query.answer()
    await edit(query, text, InlineKeyboardMarkup(rows))


async def send_royal(
    update: Update, context: ContextTypes.DEFAULT_TYPE, message, name: str
) -> None:
    lang = lang_of(update, context)
    designs = get_royal_designs(name)
    rows = [[copy_button(design, design)] for design in designs]
    rows.append(
        [
            InlineKeyboardButton(
                f"🎨 {tr(lang, 'collections_title')}", callback_data="col:home"
            ),
            InlineKeyboardButton("🏠 Menu", callback_data="menu:home"),
        ]
    )
    await message.reply_text(
        "👑 <b>Royal Frames</b> · "
        f"<code>{escape(name)}</code>\n{DIVIDER}\n"
        f"<i>12 · {tr(lang, 'tap_copy')}</i>" + full_text_list(designs),
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode=HTML,
    )


# ----------------------------------------------------------------------------
# Name card
# ----------------------------------------------------------------------------


def card_style_rows(lang: str) -> list[list[InlineKeyboardButton]]:
    rows = [
        [InlineKeyboardButton(spec["label"], callback_data=f"card:{key}")]
        for key, spec in cards.STYLES.items()
    ]
    rows.append(home_button(lang))
    return rows


async def show_card_styles(
    update: Update, context: ContextTypes.DEFAULT_TYPE, message=None
) -> None:
    name = current_name(context)
    query = update.callback_query
    if not name:
        if query:
            await query.answer(T(update, context, "card_pick_first"), show_alert=True)
        return
    lang = lang_of(update, context)
    text = (
        f"🖼 <b>Name Card</b> · <code>{escape(name)}</code>\n{DIVIDER}\n"
        f"{tr(lang, 'card_choose')}"
    )
    markup = InlineKeyboardMarkup(card_style_rows(lang))
    if query:
        await query.answer()
        await edit(query, text, markup)
    elif message:
        await message.reply_text(text, reply_markup=markup, parse_mode=HTML)


async def send_card(
    update: Update, context: ContextTypes.DEFAULT_TYPE, style: str
) -> None:
    query = update.callback_query
    name = current_name(context)
    if style not in cards.STYLES or not name:
        await query.answer(T(update, context, "card_pick_first"), show_alert=True)
        return
    await query.answer("✨")
    lang = lang_of(update, context)
    try:
        data = await asyncio.to_thread(cards.render_card, name, style)
    except Exception as error:  # noqa: BLE001
        logger.exception("Card rendering failed")
        reason = f"\n\n[admin] {type(error).__name__}: {error}" if is_admin(update) else ""
        await query.message.reply_text(tr(lang, "card_failed") + reason)
        return
    await query.message.reply_photo(
        photo=data,
        caption=f"{tr(lang, 'card_ready')}",
        reply_markup=InlineKeyboardMarkup(card_style_rows(lang)),
    )


# ----------------------------------------------------------------------------
# Name entry
# ----------------------------------------------------------------------------


async def handle_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    mode = context.user_data.pop("awaiting_name", None) or "studio"

    name = update.message.text.strip()
    if not name or len(name) > MAX_NAME_LENGTH:
        context.user_data["awaiting_name"] = mode
        await update.message.reply_text(T(update, context, "name_too_long"))
        return

    context.user_data["name"] = name
    lang = lang_of(update, context)
    if mode == "username":
        handles = generate_usernames(name)
        if not handles:
            context.user_data["awaiting_name"] = mode
            await update.message.reply_text(T(update, context, "prompt_username"))
            return
        rows = [[copy_button(handle, handle)] for handle in handles[:8]]
        rows.append(
            [InlineKeyboardButton(f"➕ {len(handles)}", callback_data="un:0")]
        )
        rows.append(home_button(lang))
        await update.message.reply_text(
            f"🆔 <b>Username ideas</b> · <code>{escape(name)}</code>\n{DIVIDER}\n"
            f"<i>{tr(lang, 'tap_copy')}</i>",
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=HTML,
        )
        return
    if mode == "royal":
        await send_royal(update, context, update.message, name)
        return
    if mode == "card":
        await show_card_styles(update, context, update.message)
        return
    await show_collections(update, context)


# ----------------------------------------------------------------------------
# Name Boutique
# ----------------------------------------------------------------------------


async def show_boutique_home(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query:
        return
    lang = lang_of(update, context)
    buttons = [
        InlineKeyboardButton(title, callback_data=f"bq:{index}")
        for index, (_key, title, _tagline, _frames, _names) in enumerate(CATEGORIES)
    ]
    rows = pair_rows(buttons)
    rows.append(
        [
            InlineKeyboardButton(tr(lang, "btn_surprise"), callback_data="menu:random"),
            InlineKeyboardButton(tr(lang, "btn_saved"), callback_data="fv:0"),
        ]
    )
    rows.append(home_button(lang))
    await query.answer()
    await edit(
        query,
        f"💎 <b>{tr(lang, 'boutique_title')}</b>\n{DIVIDER}\n"
        f"<i>{tr(lang, 'boutique_count', names=len(NICKNAMES), sections=len(CATEGORIES))} "
        f"{tr(lang, 'boutique_hint')}</i>\n\n{tr(lang, 'choose_section')}",
        InlineKeyboardMarkup(rows),
    )


async def show_boutique_category(
    update: Update, context: ContextTypes.DEFAULT_TYPE, index: int
) -> None:
    query = update.callback_query
    if not query:
        return
    if not 0 <= index < len(CATEGORIES):
        await query.answer("That section is not available.", show_alert=True)
        return

    lang = lang_of(update, context)
    _key, title, tagline, entries = get_category(index)
    rows = [
        [item_button(context, design, design, f"sv:b:{index}:{position}")]
        for position, (_name, design) in enumerate(entries)
    ]
    rows.append(save_toggle_row(update, context, f"bq:{index}"))
    total = len(CATEGORIES)
    rows.append(
        [
            InlineKeyboardButton("‹ Prev", callback_data=f"bq:{(index - 1) % total}"),
            InlineKeyboardButton(f"· {index + 1}/{total} ·", callback_data="noop"),
            InlineKeyboardButton("Next ›", callback_data=f"bq:{(index + 1) % total}"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton("💎 All sections", callback_data="menu:boutique"),
            InlineKeyboardButton(tr(lang, "btn_surprise"), callback_data="menu:random"),
        ]
    )
    rows.append(home_button(lang))
    await query.answer()
    await edit(
        query,
        f"<b>{escape(title)}</b>\n{DIVIDER}\n<i>{escape(tagline)}</i>\n\n"
        f"{tr(lang, 'tap_copy')} ✨"
        + full_text_list([design for _name, design in entries])
        + save_note(update, context),
        InlineKeyboardMarkup(rows),
    )


async def show_random_name(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query:
        return
    lang = lang_of(update, context)
    _key, name, design = random.choice(NAME_DESIGNS)
    context.user_data["suggested_nickname"] = name
    await query.answer()
    await edit(
        query,
        "🎲 <b>Signature name</b>\n"
        f"{DIVIDER}\n"
        f"<code>{escape(design)}</code>\n\n"
        f"<i>Plain:</i> <code>{escape(name)}</code>",
        InlineKeyboardMarkup(
            [
                [copy_button(design, design)],
                [copy_button(f"📋 {name}", name)],
                [
                    InlineKeyboardButton("🎲", callback_data="menu:random"),
                    InlineKeyboardButton("🎨 Style", callback_data="rnd:style"),
                    InlineKeyboardButton("🖼 Card", callback_data="rnd:card"),
                ],
                [InlineKeyboardButton("💎 Name Boutique", callback_data="menu:boutique")],
                home_button(lang),
            ]
        ),
    )


# ----------------------------------------------------------------------------
# Symbol Vault
# ----------------------------------------------------------------------------


async def show_symbol_home(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query:
        return
    lang = lang_of(update, context)
    buttons = [
        InlineKeyboardButton(title, callback_data=f"sym:{index}:0")
        for index, (title, _symbols) in enumerate(SYMBOL_SECTIONS)
    ]
    rows = pair_rows(buttons)
    rows.append(home_button(lang))
    await query.answer()
    await edit(
        query,
        f"🌸 <b>{tr(lang, 'symbols_title')}</b>\n{DIVIDER}\n"
        f"<i>{tr(lang, 'symbols_count', symbols=SYMBOL_TOTAL, sections=len(SYMBOL_SECTIONS))} "
        f"{tr(lang, 'symbols_hint')}</i>\n\n{tr(lang, 'choose_section')}",
        InlineKeyboardMarkup(rows),
    )


async def show_symbol_section(
    update: Update, context: ContextTypes.DEFAULT_TYPE, index: int, page: int = 0
) -> None:
    query = update.callback_query
    if not query:
        return
    if not 0 <= index < len(SYMBOL_SECTIONS):
        await query.answer("That section is not available.", show_alert=True)
        return
    lang = lang_of(update, context)
    title, symbols = get_symbol_section(index)
    pages = page_count(len(symbols), SYMBOLS_PER_PAGE)
    page = min(max(page, 0), pages - 1)
    chunk = symbols[page * SYMBOLS_PER_PAGE : (page + 1) * SYMBOLS_PER_PAGE]

    buttons = [copy_button(symbol, symbol) for symbol in chunk]
    rows = [
        buttons[start : start + SYMBOLS_PER_ROW]
        for start in range(0, len(buttons), SYMBOLS_PER_ROW)
    ]
    if pages > 1:
        rows.append(nav_row(f"sym:{index}", page, pages))
    total_sections = len(SYMBOL_SECTIONS)
    rows.append(
        [
            InlineKeyboardButton(
                "« Prev", callback_data=f"sym:{(index - 1) % total_sections}:0"
            ),
            InlineKeyboardButton("🌸 Sections", callback_data="menu:symbols"),
            InlineKeyboardButton(
                "Next »", callback_data=f"sym:{(index + 1) % total_sections}:0"
            ),
        ]
    )
    rows.append(home_button(lang))
    await query.answer()
    await edit(
        query,
        f"<b>{escape(title)}</b> · {len(symbols)}\n{DIVIDER}\n"
        f"<i>{tr(lang, 'symbols_hint')}</i>",
        InlineKeyboardMarkup(rows),
    )


# ----------------------------------------------------------------------------
# List vaults: kaomoji, cute combos, bio lines, dividers, usernames
# ----------------------------------------------------------------------------


async def _show_item_list(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    title: str,
    tagline: str,
    items: list[str],
    page: int,
    page_callback: str,
    save_prefix: str,
    extra_rows: list[list[InlineKeyboardButton]] | None = None,
) -> None:
    query = update.callback_query
    lang = lang_of(update, context)
    pages = page_count(len(items), LIST_ITEMS_PER_PAGE)
    page = min(max(page, 0), pages - 1)
    chunk = items[page * LIST_ITEMS_PER_PAGE : (page + 1) * LIST_ITEMS_PER_PAGE]
    rows = [
        [item_button(context, item, item, f"{save_prefix}:{page}:{index}")]
        for index, item in enumerate(chunk)
    ]
    rows.append(save_toggle_row(update, context, f"{page_callback}:{page}"))
    if pages > 1:
        rows.append(nav_row(page_callback, page, pages))
    rows.extend(extra_rows or [])
    rows.append(home_button(lang))
    await query.answer()
    await edit(
        query,
        f"<b>{escape(title)}</b>\n{DIVIDER}\n"
        f"<i>{escape(tagline)} · {len(items)} · {tr(lang, 'tap_copy')}</i>"
        + full_text_list(chunk, page * LIST_ITEMS_PER_PAGE + 1)
        + save_note(update, context),
        InlineKeyboardMarkup(rows),
    )


async def show_vault(
    update: Update, context: ContextTypes.DEFAULT_TYPE, key: str, page: int
) -> None:
    query = update.callback_query
    if not query:
        return
    if key not in VAULTS:
        await query.answer("That section is not available.", show_alert=True)
        return
    title, tagline, items = VAULTS[key]
    await _show_item_list(
        update,
        context,
        title=title,
        tagline=tagline,
        items=items,
        page=page,
        page_callback=f"vt:{key}",
        save_prefix=f"sv:v:{key}",
        extra_rows=[
            [
                InlineKeyboardButton("🌸 Symbols", callback_data="menu:symbols"),
                InlineKeyboardButton("🎨 Studio", callback_data="menu:studio"),
            ]
        ],
    )


async def show_usernames(
    update: Update, context: ContextTypes.DEFAULT_TYPE, page: int
) -> None:
    query = update.callback_query
    if not query:
        return
    name = current_name(context)
    handles = generate_usernames(name) if name else []
    if not handles:
        await query.answer(T(update, context, "prompt_username"), show_alert=True)
        return
    await _show_item_list(
        update,
        context,
        title=f"🆔 Username ideas · {name}",
        tagline="Instagram, Telegram and more",
        items=handles,
        page=page,
        page_callback="un",
        save_prefix="sv:u",
        extra_rows=[
            [InlineKeyboardButton("✏️", callback_data="menu:username")]
        ],
    )


# ----------------------------------------------------------------------------
# Favourites (My Saved)
# ----------------------------------------------------------------------------


def resolve_save_item(context: ContextTypes.DEFAULT_TYPE, data: str) -> str | None:
    """Turn a "sv:..." callback back into the exact text that was on the button."""
    parts = data.split(":")
    try:
        kind = parts[1]
        if kind == "s":
            _, _, key, page, index = parts
            designs = generate_collection(current_name(context) or "", key)
            return get_design_page(designs, int(page))[int(index)]
        if kind == "b":
            _, _, category, position = parts
            return get_category(int(category))[3][int(position)][1]
        if kind == "v":
            _, _, key, page, index = parts
            return VAULTS[key][2][int(page) * LIST_ITEMS_PER_PAGE + int(index)]
        if kind == "u":
            _, _, page, index = parts
            handles = generate_usernames(current_name(context) or "")
            return handles[int(page) * LIST_ITEMS_PER_PAGE + int(index)]
    except (IndexError, KeyError, ValueError, TypeError):
        return None
    return None


async def save_item(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    text = resolve_save_item(context, query.data)
    user = update.effective_user
    if not text or not user:
        await query.answer("This item is not available any more.", show_alert=True)
        return
    added = users.add_favorite(user.id, text)
    await query.answer(T(update, context, "saved_toast" if added else "already_saved"))


async def toggle_save_mode(
    update: Update, context: ContextTypes.DEFAULT_TYPE, here: str
) -> None:
    context.user_data["save_mode"] = not save_mode_on(context)
    await dispatch(update, context, here)


async def show_saved(
    update: Update, context: ContextTypes.DEFAULT_TYPE, page: int
) -> None:
    query = update.callback_query
    user = update.effective_user
    if not query or not user:
        return
    lang = lang_of(update, context)
    saved = users.list_favorites(user.id)
    if not saved:
        await query.answer()
        await edit(
            query,
            f"⭐ <b>{tr(lang, 'saved_title')}</b>\n{DIVIDER}\n{tr(lang, 'saved_empty')}",
            InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton(tr(lang, "btn_studio"), callback_data="menu:studio")],
                    home_button(lang),
                ]
            ),
        )
        return
    pages = page_count(len(saved), LIST_ITEMS_PER_PAGE)
    page = min(max(page, 0), pages - 1)
    chunk = saved[page * LIST_ITEMS_PER_PAGE : (page + 1) * LIST_ITEMS_PER_PAGE]
    rows = [[copy_button(item, item)] for item in chunk]
    if pages > 1:
        rows.append(nav_row("fv", page, pages))
    rows.append([InlineKeyboardButton(tr(lang, "clear_all"), callback_data="fvc:ask")])
    rows.append(home_button(lang))
    await query.answer()
    await edit(
        query,
        f"⭐ <b>{tr(lang, 'saved_title')}</b> · {len(saved)}\n{DIVIDER}\n"
        f"<i>{tr(lang, 'saved_hint')}</i>"
        + full_text_list(chunk, page * LIST_ITEMS_PER_PAGE + 1),
        InlineKeyboardMarkup(rows),
    )


async def clear_saved(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = update.effective_user
    lang = lang_of(update, context)
    if query.data == "fvc:yes" and user:
        users.clear_favorites(user.id)
        await query.answer(tr(lang, "cleared"))
        await show_saved(update, context, 0)
        return
    await query.answer()
    await edit(
        query,
        f"🗑 {tr(lang, 'clear_confirm')}",
        InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(tr(lang, "yes"), callback_data="fvc:yes"),
                    InlineKeyboardButton(tr(lang, "cancel"), callback_data="fv:0"),
                ]
            ]
        ),
    )


# ----------------------------------------------------------------------------
# Help / About
# ----------------------------------------------------------------------------


def help_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    lang = lang_of(update, context)
    return (
        f"📖 <b>{tr(lang, 'help_title')}</b>\n{DIVIDER}\n"
        + tr(lang, "help_body", bot=bot_username(context))
    )


def about_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    lang = lang_of(update, context)
    return f"✨ <b>About 𝓑𝓵𝓸𝓸𝓶𝓸𝓻𝓪</b>\n{DIVIDER}\n{tr(lang, 'about_body')}"


async def show_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await edit(
        query,
        help_text(update, context),
        InlineKeyboardMarkup([home_button(lang_of(update, context))]),
    )


async def show_about(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await edit(
        query,
        about_text(update, context),
        InlineKeyboardMarkup([home_button(lang_of(update, context))]),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            help_text(update, context),
            reply_markup=InlineKeyboardMarkup([home_button(lang_of(update, context))]),
            parse_mode=HTML,
        )


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            about_text(update, context),
            reply_markup=InlineKeyboardMarkup([home_button(lang_of(update, context))]),
            parse_mode=HTML,
        )


# ----------------------------------------------------------------------------
# Inline mode:  @YourBot Aria
# ----------------------------------------------------------------------------


def build_inline_designs(name: str, limit: int = INLINE_RESULTS) -> list[tuple[str, str]]:
    """(design, collection label) pairs: a few classics, then each theme."""
    picks: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(design: str, label: str) -> None:
        if design not in seen and len(picks) < limit:
            seen.add(design)
            picks.append((design, label))

    classic = generate_collection(name, "g_classic")
    for design in classic[:6]:
        add(design, collection_label("g_classic"))
    themes = [key for key in COLLECTION_ORDER if not key.startswith("g_")]
    for depth in range(6):
        for key in themes:
            designs = generate_collection(name, key)
            if depth < len(designs):
                add(designs[depth], collection_label(key))
    return picks


def build_inline_names(count: int = 30) -> list[tuple[str, str]]:
    sample = random.sample(NAME_DESIGNS, min(count, len(NAME_DESIGNS)))
    return [(design, name) for _key, name, design in sample]


async def inline_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.inline_query
    if not query:
        return
    text = query.query.strip()
    if text and len(text) <= MAX_NAME_LENGTH:
        pairs = build_inline_designs(text)
    else:
        pairs = build_inline_names()
    results = [
        InlineQueryResultArticle(
            id=f"r{index}",
            title=design,
            description=label,
            input_message_content=InputTextMessageContent(design),
        )
        for index, (design, label) in enumerate(pairs[:INLINE_RESULTS])
    ]
    await query.answer(results, cache_time=30, is_personal=False)


# ----------------------------------------------------------------------------
# Users, admin tools and broadcast
# ----------------------------------------------------------------------------


async def track_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Remember everyone who talks to the bot privately."""
    user = update.effective_user
    chat = update.effective_chat
    if user and chat and chat.type == "private" and not user.is_bot:
        users.add_user(user.id, user.first_name, user.username)


async def my_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message and update.effective_user:
        await update.message.reply_text(
            f"Your Telegram ID: <code>{update.effective_user.id}</code>",
            parse_mode=HTML,
        )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    if not is_admin(update):
        await update.message.reply_text(
            "🔒 /stats is only for the bot admin.\n"
            "Admins: send /myid, put the number in ADMIN_IDS in .env, "
            "then restart the bot."
        )
        return
    active, total = users.counts()
    await update.message.reply_text(
        "📊 <b>Bloomora stats</b>\n"
        f"Active users: <b>{active}</b>\n"
        f"Blocked / left: <b>{total - active}</b>\n"
        f"Total ever: <b>{total}</b>",
        parse_mode=HTML,
    )


BROADCAST_HELP = (
    "📣 <b>Broadcast</b>\n"
    f"{DIVIDER}\n"
    "<b>Photo / video / file / sticker / any post:</b>\n"
    "1. Send it to this bot (add a caption if you like).\n"
    "2. Reply to that message with <code>/broadcast</code>\n\n"
    "<b>Plain text:</b>\n"
    "<code>/broadcast Your update here</code>\n\n"
    "You will get a preview and a confirm button before anything is sent."
)


async def broadcast_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.message
    if not message:
        return
    if not is_admin(update):
        await message.reply_text("🔒 /broadcast is only for the bot admin.")
        return

    source = message.reply_to_message
    text = " ".join(context.args).strip() if context.args else ""
    if source is not None:
        pending = {"kind": "copy", "chat_id": source.chat_id, "message_id": source.message_id}
    elif text:
        pending = {"kind": "text", "text": message.text.split(None, 1)[1]}
    else:
        await message.reply_text(BROADCAST_HELP, parse_mode=HTML)
        return

    active, _total = users.counts()
    if active == 0:
        await message.reply_text("No users yet — nobody has started the bot.")
        return

    context.user_data["pending_broadcast"] = pending
    await message.reply_text("👇 <b>Preview</b> — this is what users will receive:", parse_mode=HTML)
    if pending["kind"] == "copy":
        await context.bot.copy_message(
            chat_id=message.chat_id,
            from_chat_id=pending["chat_id"],
            message_id=pending["message_id"],
        )
    else:
        await message.reply_text(pending["text"])
    await message.reply_text(
        f"Send this to <b>{active}</b> users?",
        reply_markup=InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(f"✅ Send to {active}", callback_data="bc:send"),
                    InlineKeyboardButton("✖️ Cancel", callback_data="bc:cancel"),
                ]
            ]
        ),
        parse_mode=HTML,
    )


async def broadcast_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not is_admin(update):
        await query.answer("Admins only.", show_alert=True)
        return

    pending = context.user_data.pop("pending_broadcast", None)
    if query.data == "bc:cancel" or not pending:
        await query.answer("Cancelled." if pending else "Nothing to send.")
        await query.edit_message_text("✖️ Broadcast cancelled.")
        return

    user_ids = users.active_user_ids()
    admin_chat = query.message.chat_id
    await query.answer("Sending…")
    await query.edit_message_text(f"📤 Sending to {len(user_ids)} users…")
    context.application.create_task(
        _deliver(context, pending, user_ids, admin_chat)
    )


async def _deliver(
    context: ContextTypes.DEFAULT_TYPE,
    pending: dict,
    user_ids: list[int],
    admin_chat: int,
) -> None:
    bot = context.bot

    async def send_one(user_id: int):
        if pending["kind"] == "copy":
            return await bot.copy_message(
                chat_id=user_id,
                from_chat_id=pending["chat_id"],
                message_id=pending["message_id"],
            )
        return await bot.send_message(chat_id=user_id, text=pending["text"])

    async def progress(done: int, total: int) -> None:
        await bot.send_message(admin_chat, f"📤 {done}/{total} processed…")

    try:
        result = await run_broadcast(user_ids, send_one, on_progress=progress)
    except Exception:
        logger.exception("Broadcast crashed")
        await bot.send_message(admin_chat, "❌ Broadcast stopped because of an error.")
        return

    for user_id in result.blocked:
        users.deactivate_user(user_id)
    await bot.send_message(
        admin_chat,
        "✅ <b>Broadcast finished</b>\n"
        f"Delivered: <b>{result.sent}</b>\n"
        f"Blocked / left (removed): <b>{len(result.blocked)}</b>\n"
        f"Failed: <b>{len(result.failed)}</b>",
        parse_mode=HTML,
    )


# ----------------------------------------------------------------------------
# Router
# ----------------------------------------------------------------------------


async def dispatch(
    update: Update, context: ContextTypes.DEFAULT_TYPE, data: str
) -> None:
    query = update.callback_query
    lang = lang_of(update, context)

    if data == "noop":
        await query.answer()
    elif data.startswith("sm:"):
        await toggle_save_mode(update, context, data[3:])
    elif data.startswith("sv:"):
        await save_item(update, context)
    elif data.startswith("sec:"):
        try:
            _, key, page = data.split(":")
            await show_section_page(update, context, key, int(page))
        except ValueError:
            await query.answer("That page is not available.", show_alert=True)
    elif data.startswith("bq:"):
        try:
            await show_boutique_category(update, context, int(data[3:]))
        except ValueError:
            await query.answer("That section is not available.", show_alert=True)
    elif data.startswith("sym:"):
        try:
            _, index, page = data.split(":")
            await show_symbol_section(update, context, int(index), int(page))
        except ValueError:
            await query.answer("That section is not available.", show_alert=True)
    elif data.startswith("vt:"):
        try:
            _, key, page = data.split(":")
            await show_vault(update, context, key, int(page))
        except ValueError:
            await query.answer("That page is not available.", show_alert=True)
    elif data.startswith("un:"):
        try:
            await show_usernames(update, context, int(data[3:]))
        except ValueError:
            await query.answer("That page is not available.", show_alert=True)
    elif data.startswith("fvc:"):
        await clear_saved(update, context)
    elif data.startswith("fv:"):
        try:
            await show_saved(update, context, int(data[3:]))
        except ValueError:
            await query.answer("That page is not available.", show_alert=True)
    elif data == "col:home":
        await show_collections(update, context)
    elif data == "royal:current":
        name = current_name(context)
        if not name:
            await query.answer(T(update, context, "send_name_first"), show_alert=True)
        else:
            await query.answer()
            await send_royal(update, context, query.message, name)
    elif data == "card:pick":
        await show_card_styles(update, context)
    elif data.startswith("card:"):
        await send_card(update, context, data[5:])
    elif data == "lang:toggle":
        await toggle_language(update, context)
    elif data == "menu:studio":
        await show_name_prompt(update, context, "studio")
    elif data == "menu:royal":
        await show_name_prompt(update, context, "royal")
    elif data == "menu:username":
        await show_name_prompt(update, context, "username")
    elif data == "menu:card":
        await show_name_prompt(update, context, "card")
    elif data == "menu:boutique":
        await show_boutique_home(update, context)
    elif data == "menu:symbols":
        await show_symbol_home(update, context)
    elif data == "menu:random":
        await show_random_name(update, context)
    elif data in ("rnd:style", "rnd:card"):
        nickname = context.user_data.get("suggested_nickname")
        if not nickname:
            await query.answer("Generate a name idea first.", show_alert=True)
            return
        context.user_data["name"] = nickname
        if data == "rnd:card":
            await show_card_styles(update, context)
        else:
            await show_collections(update, context)
    elif data == "menu:help":
        await show_help(update, context)
    elif data == "menu:about":
        await show_about(update, context)
    elif data == "menu:home":
        context.user_data.pop("awaiting_name", None)
        await query.answer()
        await edit(query, menu_text(lang), main_menu(lang))
    else:
        await query.answer("This option is not available.", show_alert=True)


async def handle_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    if query.data.startswith("bc:"):
        await broadcast_callback(update, context)
        return
    await dispatch(update, context, query.data)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Unhandled error", exc_info=context.error)


PUBLIC_COMMANDS = [
    BotCommand("start", "Open the Bloomora menu"),
    BotCommand("help", "How to use the bot"),
    BotCommand("about", "About Bloomora"),
    BotCommand("language", "English / हिन्दी"),
    BotCommand("myid", "Show your Telegram ID"),
]
ADMIN_COMMANDS = PUBLIC_COMMANDS + [
    BotCommand("stats", "Users count (admin)"),
    BotCommand("broadcast", "Send a post to all users (admin)"),
]


async def register_commands(application: Application) -> None:
    """Publish the command menu so BotFather's /setcommands is not needed."""
    try:
        await application.bot.set_my_commands(
            PUBLIC_COMMANDS, scope=BotCommandScopeDefault()
        )
        for admin_id in admin_ids():
            await application.bot.set_my_commands(
                ADMIN_COMMANDS, scope=BotCommandScopeChat(chat_id=admin_id)
            )
    except Exception:
        logger.exception("Could not set the command menu")


def main() -> None:
    load_dotenv()
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is missing. Add your BotFather token to a local "
            ".env file; never share it in chat or commit it."
        )

    users.init_db()
    cards.ensure_banner()
    card_ok, card_note = cards.self_check()
    if card_ok and card_note == "ok":
        logger.info("Name cards: ok")
    elif card_ok:
        logger.warning("Name cards: %s", card_note)
    else:
        logger.error("Name cards are NOT working: %s", card_note)
    if not admin_ids():
        logger.warning("ADMIN_IDS is empty - /broadcast is disabled until you set it.")

    application = (
        Application.builder().token(token).post_init(register_commands).build()
    )
    # group -1 runs before everything else and records every private user.
    application.add_handler(TypeHandler(Update, track_user), group=-1)
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("about", about_command))
    application.add_handler(CommandHandler("language", language_command))
    application.add_handler(CommandHandler("myid", my_id))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("broadcast", broadcast_command))
    application.add_handler(InlineQueryHandler(inline_query))
    application.add_handler(CallbackQueryHandler(handle_callback))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_name)
    )
    application.add_error_handler(on_error)
    logger.info("Bloomora is starting.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
