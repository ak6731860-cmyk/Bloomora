import asyncio
import re
import datetime
import glob
import io
import logging
import os
import random
import tempfile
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
import couple_cards
import couples
import translit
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
    MIX_FRAMES,
    generate_designs,
    get_design_page,
    get_royal_designs,
    get_symbol_pack,
    get_symbol_section,
    mix_name,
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

# Premium card styles unlock after this many invited friends (0 = everything open)
REF_UNLOCK = int(os.getenv("REF_UNLOCK", "3") or 0)
PREMIUM_STYLES = {"emerald", "platinum"}
BACKUP_HOURS = float(os.getenv("BACKUP_HOURS", "24") or 24)
BACKUP_KEEP = 7
BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")
MAX_PHOTO_BYTES = 10 * 1024 * 1024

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


def track(update: Update, feature: str) -> None:
    """Count feature use for /stats. Never allowed to break the bot."""
    user = update.effective_user
    if user:
        try:
            users.log_event(user.id, feature)
        except Exception:  # noqa: BLE001
            logger.exception("Could not log %s", feature)


def locked_styles(update: Update) -> set[str]:
    """Premium card styles this user has not unlocked yet."""
    user = update.effective_user
    if REF_UNLOCK <= 0 or not user or user.id in admin_ids():
        return set()
    if users.referral_count(user.id) >= REF_UNLOCK:
        return set()
    return set(PREMIUM_STYLES)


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
            [button("btn_royal", "menu:royal"), button("btn_mix", "menu:mix")],
            [button("btn_tools", "menu:tools"), button("btn_cards", "menu:cards")],
            [button("btn_saved", "fv:0"), button("btn_surprise", "menu:random")],
            [
                button("btn_invite", "menu:invite"),
                button("btn_help", "menu:help"),
                button("btn_language", "lang:toggle"),
            ],
        ]
    )


def tools_menu(lang: str) -> InlineKeyboardMarkup:
    def button(key: str, data: str) -> InlineKeyboardButton:
        return InlineKeyboardButton(tr(lang, key), callback_data=data)

    return InlineKeyboardMarkup(
        [
            [button("btn_symbols", "menu:symbols"), button("btn_kaomoji", "vt:kao:0")],
            [button("btn_cute", "vt:cute:0"), button("btn_bio", "vt:bio:0")],
            [button("btn_dividers", "vt:div:0"), button("btn_usernames", "menu:username")],
            [button("btn_convert", "menu:convert")],
            home_button(lang),
        ]
    )


def cards_menu(lang: str) -> InlineKeyboardMarkup:
    def button(key: str, data: str) -> InlineKeyboardButton:
        return InlineKeyboardButton(tr(lang, key), callback_data=data)

    return InlineKeyboardMarkup(
        [
            [button("btn_card", "menu:card"), button("btn_photo", "menu:photo")],
            [button("btn_couple_all", "menu:couple"), button("btn_lovecard", "menu:lovecard")],
            [button("btn_wedding", "menu:wedding")],
            home_button(lang),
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
    context.user_data.pop("awaiting_photo", None)
    message = update.message
    if not message:
        return
    await apply_invite(update, context)
    lang = lang_of(update, context)
    caption, markup = menu_text(lang), main_menu(lang)

    path = cards.ensure_banner()  # today's banner (festival / weekday) or your own logo
    ids = context.application.bot_data.setdefault("banner_ids", {})
    banner = ids.get(path)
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
                    ids[path] = sent.photo[-1].file_id
            return
        except Exception:
            logger.exception("Could not send the banner; sending text instead")
            ids.pop(path, None)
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
        "couple": "💞 <b>Couple Names</b>",
        "convert": "🔤 <b>Name Converter</b>",
        "mix": "🌀 <b>Surprise Mix</b>",
        "wedding": "💍 <b>Wedding Card</b>",
        "lovecard": "💘 <b>Love Card</b>",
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


def card_style_rows(
    lang: str, lock: set[str] | None = None, prefix: str = "card"
) -> list[list[InlineKeyboardButton]]:
    lock = lock or set()
    buttons = [
        InlineKeyboardButton(
            ("🔒 " if key in lock else "") + f"{index}. {spec['label']}",
            callback_data=f"{prefix}:{key}",
        )
        for index, (key, spec) in enumerate(cards.STYLES.items(), 1)
    ]
    rows = pair_rows(buttons)
    rows.append(home_button(lang))
    return rows


async def show_card_styles(
    update: Update, context: ContextTypes.DEFAULT_TYPE, message=None
) -> None:
    """Send ONE picture with every style side by side, plus numbered buttons."""
    name = current_name(context)
    query = update.callback_query
    if not name:
        if query:
            await query.answer(T(update, context, "card_pick_first"), show_alert=True)
        return
    lang = lang_of(update, context)
    lock = locked_styles(update)
    target = message or (query.message if query else None)
    if query:
        await query.answer("✨")
    if target is None:
        return
    caption = (
        f"🖼 <b>Name Card</b> · <code>{escape(name)}</code>\n{DIVIDER}\n"
        f"{tr(lang, 'card_choose')}"
    )
    if lock:
        caption += "\n" + tr(lang, "style_locked_hint", need=REF_UNLOCK)
    markup = InlineKeyboardMarkup(card_style_rows(lang, lock))
    cache = context.application.bot_data.setdefault("collages", {})
    key = (name, tuple(sorted(lock)))
    try:
        await target.chat.send_action("upload_photo")
        if key not in cache:
            if len(cache) > 20:
                cache.clear()
            cache[key] = await asyncio.to_thread(cards.render_collage, name, lock)
        await target.reply_photo(photo=cache[key], caption=caption, reply_markup=markup, parse_mode=HTML)
    except Exception:  # noqa: BLE001
        logger.exception("Could not build the style preview; sending buttons only")
        await target.reply_text(caption, reply_markup=markup, parse_mode=HTML)


async def send_invite_hint(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query and query.message:
        await query.message.reply_text(
            T(update, context, "style_locked_hint", need=REF_UNLOCK)
            + "\n" + T(update, context, "invite_cta"),
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton(T(update, context, "btn_invite"), callback_data="menu:invite")]]
            ),
        )


async def send_card(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    style: str,
    with_photo: bool = False,
) -> None:
    query = update.callback_query
    name = current_name(context)
    photo = context.user_data.get("photo_bytes") if with_photo else None
    if style not in cards.STYLES or not name or (with_photo and not photo):
        await query.answer(T(update, context, "card_pick_first"), show_alert=True)
        return
    if style in locked_styles(update):
        await query.answer(T(update, context, "style_locked_toast", need=REF_UNLOCK), show_alert=True)
        await send_invite_hint(update, context)
        return
    await query.answer("✨")
    lang = lang_of(update, context)
    try:
        await query.message.chat.send_action("upload_photo")
        data = await asyncio.to_thread(cards.render_card, name, style, photo)
    except Exception as error:  # noqa: BLE001
        logger.exception("Card rendering failed")
        reason = f"\n\n[admin] {type(error).__name__}: {error}" if is_admin(update) else ""
        await query.message.reply_text(tr(lang, "card_failed") + reason)
        return
    track(update, "photo_card" if with_photo else "card")
    prefix = "pc" if with_photo else "card"
    await query.message.reply_photo(
        photo=data,
        caption=f"{tr(lang, 'card_ready')}",
        reply_markup=InlineKeyboardMarkup(
            card_style_rows(lang, locked_styles(update), prefix)
        ),
    )


# ----------------------------------------------------------------------------
# Photo card
# ----------------------------------------------------------------------------


async def show_photo_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    context.user_data.pop("awaiting_name", None)
    context.user_data["awaiting_photo"] = True
    if query:
        await query.answer()
        await query.message.reply_text(
            f"📸 <b>Photo Card</b>\n{DIVIDER}\n{T(update, context, 'prompt_photo')}",
            parse_mode=HTML,
        )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if not message or not context.user_data.get("awaiting_photo"):
        return  # e.g. the admin sending a post to broadcast: not for us
    document = message.document
    file = message.photo[-1] if message.photo else document
    if file is None or (document and not (document.mime_type or "").startswith("image/")):
        return
    if (getattr(file, "file_size", 0) or 0) > MAX_PHOTO_BYTES:
        await message.reply_text(T(update, context, "photo_bad"))
        return
    try:
        telegram_file = await file.get_file()
        data = bytes(await telegram_file.download_as_bytearray())
        from PIL import Image

        Image.open(io.BytesIO(data)).verify()
    except Exception:  # noqa: BLE001
        logger.exception("Could not read the photo")
        await message.reply_text(T(update, context, "photo_bad"))
        return
    # The picture is kept in memory only (never written to disk).
    context.user_data["photo_bytes"] = data
    context.user_data.pop("awaiting_photo", None)
    caption = (message.caption or "").strip()
    if caption and len(caption) <= MAX_NAME_LENGTH:
        context.user_data["name"] = caption
        await show_photo_styles(update, context, message)
    else:
        context.user_data["awaiting_name"] = "photo_name"
        await message.reply_text(T(update, context, "photo_need_name"))


async def show_photo_styles(
    update: Update, context: ContextTypes.DEFAULT_TYPE, message
) -> None:
    lang = lang_of(update, context)
    lock = locked_styles(update)
    text = f"📸 <b>Photo Card</b> · <code>{escape(current_name(context) or '')}</code>\n{DIVIDER}\n{tr(lang, 'card_choose')}"
    if lock:
        text += "\n" + tr(lang, "style_locked_hint", need=REF_UNLOCK)
    await message.reply_text(
        text, reply_markup=InlineKeyboardMarkup(card_style_rows(lang, lock, "pc")), parse_mode=HTML
    )


COUPLE_STYLE_ROWS = 2


def couple_style_rows(lang: str) -> list[list[InlineKeyboardButton]]:
    buttons = [
        InlineKeyboardButton(f"{index}. {spec['label']}", callback_data=f"cc:{key}")
        for index, (key, spec) in enumerate(couple_cards.COUPLE_STYLES.items(), 1)
    ]
    rows = pair_rows(buttons)
    rows.append(home_button(lang))
    return rows


async def show_couple_styles(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """One picture with all the love-card themes, then numbered buttons."""
    query = update.callback_query
    pair = context.user_data.get("couple")
    if not pair:
        if query:
            await query.answer(T(update, context, "couple_first"), show_alert=True)
        return
    lang = lang_of(update, context)
    if query:
        await query.answer("💞")
    target = query.message if query else update.message
    caption = (
        f"💞 <b>{escape(pair[0])} &amp; {escape(pair[1])}</b>\n{DIVIDER}\n"
        f"{tr(lang, 'couple_choose')}"
    )
    markup = InlineKeyboardMarkup(couple_style_rows(lang))
    cache = context.application.bot_data.setdefault("couple_collages", {})
    try:
        await target.chat.send_action("upload_photo")
        if pair not in cache:
            if len(cache) > 12:
                cache.clear()
            cache[pair] = await asyncio.to_thread(couple_cards.render_couple_collage, *pair)
        await target.reply_photo(photo=cache[pair], caption=caption, reply_markup=markup, parse_mode=HTML)
    except Exception as error:  # noqa: BLE001
        logger.exception("Could not build the couple preview")
        reason = f"\n\n[admin] {type(error).__name__}: {error}" if is_admin(update) else ""
        await target.reply_text(caption + reason, reply_markup=markup, parse_mode=HTML)


async def send_couple_card(update: Update, context: ContextTypes.DEFAULT_TYPE, style: str) -> None:
    query = update.callback_query
    pair = context.user_data.get("couple")
    if style not in couple_cards.COUPLE_STYLES or not pair:
        await query.answer(T(update, context, "couple_first"), show_alert=True)
        return
    await query.answer("💞")
    lang = lang_of(update, context)
    try:
        await query.message.chat.send_action("upload_photo")
        data = await asyncio.to_thread(couple_cards.render_couple_card, pair[0], pair[1], style)
    except Exception as error:  # noqa: BLE001
        logger.exception("Couple card failed")
        reason = f"\n\n[admin] {type(error).__name__}: {error}" if is_admin(update) else ""
        await query.message.reply_text(tr(lang, "card_failed") + reason)
        return
    track(update, "couple_card")
    await query.message.reply_photo(
        photo=data, caption=tr(lang, "couple_ready"),
        reply_markup=InlineKeyboardMarkup(couple_style_rows(lang)),
    )


# ----------------------------------------------------------------------------
# Lists made on the fly: couple names, converter, surprise mix
# ----------------------------------------------------------------------------


async def present_list(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    kind: str,
    page: int = 0,
) -> None:
    """Show a generated list (kept in user_data) as copy buttons, with paging."""
    data = context.user_data.get("lists", {}).get(kind)
    query = update.callback_query
    if not data:
        if query:
            await query.answer(T(update, context, "send_name_first"), show_alert=True)
        return
    lang = lang_of(update, context)
    items = data["items"]
    pages = page_count(len(items), LIST_ITEMS_PER_PAGE)
    page = min(max(page, 0), pages - 1)
    chunk = items[page * LIST_ITEMS_PER_PAGE : (page + 1) * LIST_ITEMS_PER_PAGE]
    rows = [
        [item_button(context, item, item, f"sv:l:{kind}:{page}:{index}")]
        for index, item in enumerate(chunk)
    ]
    rows.append(save_toggle_row(update, context, f"ls:{kind}:{page}"))
    if pages > 1:
        rows.append(nav_row(f"ls:{kind}", page, pages))
    rows.extend(data.get("extra", []))
    rows.append(home_button(lang))
    text = (
        f"<b>{escape(data['title'])}</b>\n{DIVIDER}\n"
        f"<i>{escape(data['tagline'])} · {len(items)} · {tr(lang, 'tap_copy')}</i>"
        + full_text_list(chunk, page * LIST_ITEMS_PER_PAGE + 1)
        + save_note(update, context)
    )
    markup = InlineKeyboardMarkup(rows)
    if query:
        await query.answer()
        await edit(query, text, markup)
    elif update.message:
        await update.message.reply_text(text, reply_markup=markup, parse_mode=HTML)


def store_list(context, kind, title, tagline, items, extra=None) -> None:
    context.user_data.setdefault("lists", {})[kind] = {
        "title": title, "tagline": tagline, "items": items, "extra": extra or [],
    }


async def make_couple(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> bool:
    pair = couples.split_names(text)
    if not pair:
        return False
    first, second = pair
    context.user_data["name"] = f"{first} & {second}"
    context.user_data["couple"] = (first, second)
    lang = lang_of(update, context)
    store_list(
        context, "couple", f"💞 {first} & {second}", "Couple designs",
        couples.couple_designs(first, second),
    )
    track(update, "couple")
    await present_list(update, context, "couple", 0)
    return True


_DATE_HINT = re.compile(
    r"(\d{1,2}[\s./-]+(?:\d{1,2}|[A-Za-z]{3,9})[\s./-]+\d{2,4}|\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}(?:\s+\d{2,4})?|[A-Za-z]{3,9}\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})\s*$"
)


def split_names_and_date(text: str) -> tuple[tuple[str, str] | None, str | None]:
    """'Aria & Kabir, 14 Feb 2027' or 'Aria & Kabir 14 Feb 2027' -> (names, date)."""
    text = text.replace("|", ",").replace("\n", ",").strip()
    names, _, date = text.partition(",")
    date = date.strip()
    if not date:
        found = _DATE_HINT.search(names)
        if found and found.start() > 0:
            date = found.group(1).strip()
            names = names[: found.start()]
    pair = couples.split_names(names.strip())
    if not pair or len(date) > 30:
        return None, None
    return pair, date or None


async def make_wedding(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> bool:
    pair, date = split_names_and_date(text)
    if not pair:
        return False
    context.user_data["name"] = f"{pair[0]} & {pair[1]}"
    context.user_data["couple"] = pair
    context.user_data["wedding_date"] = date
    lang = lang_of(update, context)
    markup = InlineKeyboardMarkup(wedding_style_rows(lang))
    caption = f"💍 <b>{escape(pair[0])} &amp; {escape(pair[1])}</b>\n{DIVIDER}\n{tr(lang, 'wedding_choose')}"
    try:
        await update.message.chat.send_action("upload_photo")
        data = await asyncio.to_thread(couple_cards.render_wedding_collage, pair[0], pair[1], date)
        await update.message.reply_photo(photo=data, caption=caption, reply_markup=markup, parse_mode=HTML)
    except Exception as error:  # noqa: BLE001
        logger.exception("Wedding preview failed")
        reason = f"\n\n[admin] {type(error).__name__}: {error}" if is_admin(update) else ""
        await update.message.reply_text(caption + reason, reply_markup=markup, parse_mode=HTML)
    return True


async def make_lovecard(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> bool:
    """Love Card button: two names in, the 4 love cards out (no name list)."""
    pair = couples.split_names(text)
    if not pair:
        return False
    context.user_data["name"] = f"{pair[0]} & {pair[1]}"
    context.user_data["couple"] = pair
    track(update, "lovecard")
    await show_couple_styles(update, context)
    return True


def wedding_style_rows(lang: str) -> list[list[InlineKeyboardButton]]:
    buttons = [
        InlineKeyboardButton(f"{index}. {spec['label']}", callback_data=f"wd:{key}")
        for index, (key, spec) in enumerate(couple_cards.WEDDING_STYLES.items(), 1)
    ]
    return [buttons, home_button(lang)]


async def send_wedding_card(update: Update, context: ContextTypes.DEFAULT_TYPE, style: str) -> None:
    query = update.callback_query
    pair = context.user_data.get("couple")
    if style not in couple_cards.WEDDING_STYLES or not pair:
        await query.answer(T(update, context, "wedding_first"), show_alert=True)
        return
    await query.answer("💍")
    lang = lang_of(update, context)
    try:
        await query.message.chat.send_action("upload_photo")
        data = await asyncio.to_thread(couple_cards.render_wedding_card, pair[0], pair[1], style, context.user_data.get("wedding_date"))
    except Exception as error:  # noqa: BLE001
        logger.exception("Wedding card failed")
        reason = f"\n\n[admin] {type(error).__name__}: {error}" if is_admin(update) else ""
        await query.message.reply_text(tr(lang, "card_failed") + reason)
        return
    track(update, "wedding_card")
    await query.message.reply_photo(
        photo=data, caption=tr(lang, "wedding_ready"),
        reply_markup=InlineKeyboardMarkup(wedding_style_rows(lang)),
    )


async def make_convert(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    converted, direction = translit.convert(text)
    lang = lang_of(update, context)
    if direction == "hi->en":
        latin = converted
        items = [latin] + generate_collection(latin, "g_classic")[:8]
        items += [f"{left}{latin}{right}" for left, right in couples.FRAMES[1:6]]
        title = f"🔤 {text} → {latin}"
        context.user_data["name"] = latin
    else:
        items = [converted] + [f"{left}{converted}{right}" for left, right in couples.FRAMES[1:]]
        items += [f"{converted} ({text})"]
        title = f"🔤 {text} → {converted}"
        context.user_data["name"] = text
    store_list(context, "convert", title, tr(lang, "convert_note"), items)
    track(update, "convert")
    await present_list(update, context, "convert", 0)


def random_mix(name: str, count: int = 12) -> list[str]:
    rng = random.Random()
    designs: list[str] = []
    seen: set[str] = set()
    while len(designs) < count:
        left, right = rng.choice(MIX_FRAMES)
        design = f"{left}{mix_name(name, rng.randint(0, 400))}{right}"
        if design not in seen:
            seen.add(design)
            designs.append(design)
    return designs


async def make_mix(update: Update, context: ContextTypes.DEFAULT_TYPE, name: str) -> None:
    lang = lang_of(update, context)
    context.user_data["name"] = name
    store_list(
        context, "mix", f"🌀 {name}", tr(lang, "mix_note"), random_mix(name),
        extra=[[InlineKeyboardButton(tr(lang, "btn_shuffle"), callback_data="mx:shuffle")]],
    )
    track(update, "mix")
    await present_list(update, context, "mix", 0)


async def shuffle_mix(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    name = current_name(context)
    data = context.user_data.get("lists", {}).get("mix")
    if not name or not data:
        await update.callback_query.answer(T(update, context, "send_name_first"), show_alert=True)
        return
    data["items"] = random_mix(name)
    await present_list(update, context, "mix", 0)


# ----------------------------------------------------------------------------
# Invites
# ----------------------------------------------------------------------------


async def apply_invite(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/start ref_<id>: credit the inviter once, only for brand-new users."""
    user = update.effective_user
    args = getattr(context, "args", None) or []
    is_new = context.user_data.pop("is_new_user", False)
    if not (user and args and args[0].startswith("ref_") and is_new):
        return
    try:
        referrer = int(args[0][4:])
    except ValueError:
        return
    if not users.set_referrer(user.id, referrer):
        return
    count = users.referral_count(referrer)
    lang = users.get_language(referrer)
    key = "ref_unlocked" if REF_UNLOCK and count == REF_UNLOCK else "ref_joined"
    try:
        await context.bot.send_message(referrer, tr(lang, key, count=count, need=REF_UNLOCK))
    except Exception:  # noqa: BLE001 - the inviter may have blocked the bot
        pass


async def show_invite(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user:
        return
    lang = lang_of(update, context)
    link = f"https://t.me/{bot_username(context)}?start=ref_{user.id}"
    count = users.referral_count(user.id)
    unlocked = not locked_styles(update)
    status = tr(lang, "invite_done") if unlocked else tr(lang, "invite_progress", count=count, need=REF_UNLOCK)
    from urllib.parse import quote

    share = f"https://t.me/share/url?url={quote(link)}&text={quote(tr(lang, 'invite_share'))}"
    text = (
        f"🎁 <b>{tr(lang, 'btn_invite')}</b>\n{DIVIDER}\n"
        f"{tr(lang, 'invite_body', styles=', '.join(cards.STYLES[s]['label'] for s in sorted(PREMIUM_STYLES)))}\n\n"
        f"{status}\n\n<code>{link}</code>"
    )
    markup = InlineKeyboardMarkup(
        [[InlineKeyboardButton(tr(lang, "btn_share"), url=share)], home_button(lang)]
    )
    query = update.callback_query
    if query:
        await query.answer()
        await edit(query, text, markup)
    elif update.message:
        await update.message.reply_text(text, reply_markup=markup, parse_mode=HTML)


async def invite_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await show_invite(update, context)


# ----------------------------------------------------------------------------
# Name entry
# ----------------------------------------------------------------------------


async def handle_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    mode = context.user_data.pop("awaiting_name", None) or "studio"

    name = update.message.text.strip()
    if mode == "wedding":
        if not await make_wedding(update, context, name):
            context.user_data["awaiting_name"] = mode
            await update.message.reply_text(T(update, context, "couple_bad"))
        return
    if mode == "lovecard":
        if not await make_lovecard(update, context, name):
            context.user_data["awaiting_name"] = mode
            await update.message.reply_text(T(update, context, "couple_bad"))
        return
    if mode == "couple":
        if not await make_couple(update, context, name):
            context.user_data["awaiting_name"] = mode
            await update.message.reply_text(T(update, context, "couple_bad"))
        return
    if not name or len(name) > MAX_NAME_LENGTH:
        context.user_data["awaiting_name"] = mode
        await update.message.reply_text(T(update, context, "name_too_long"))
        return

    context.user_data["name"] = name
    lang = lang_of(update, context)
    if mode == "photo_name":
        await show_photo_styles(update, context, update.message)
        return
    if mode == "convert":
        await make_convert(update, context, name)
        return
    if mode == "mix":
        await make_mix(update, context, name)
        return
    track(update, mode)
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
        if kind == "l":
            _, _, list_kind, page, index = parts
            items = context.user_data["lists"][list_kind]["items"]
            return items[int(page) * LIST_ITEMS_PER_PAGE + int(index)]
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
        + "\n\n" + tr(lang, "help_more")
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
        if users.add_user(user.id, user.first_name, user.username):
            context.user_data["is_new_user"] = True


async def my_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message and update.effective_user:
        await update.message.reply_text(
            f"Your Telegram ID: <code>{update.effective_user.id}</code>",
            parse_mode=HTML,
        )


def _days(count: int) -> float:
    return count * 86400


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
    languages = users.language_counts()
    joined, inviters = users.invite_totals()
    features = users.top_features(7)
    top = "\n".join(f"  {name}: <b>{count}</b>" for name, count in features) or "  —"
    await update.message.reply_text(
        "📊 <b>Bloomora stats</b>\n"
        f"Active users: <b>{active}</b>\n"
        f"Blocked / left: <b>{total - active}</b>\n"
        f"Total ever: <b>{total}</b>\n\n"
        f"🆕 New today: <b>{users.new_users_since(_days(1))}</b> · "
        f"7 days: <b>{users.new_users_since(_days(7))}</b>\n"
        f"🔥 Used the bot today: <b>{users.active_users_since(_days(1))}</b> · "
        f"7 days: <b>{users.active_users_since(_days(7))}</b>\n"
        f"🌐 English: <b>{languages.get('en', 0)}</b> · हिन्दी: <b>{languages.get('hi', 0)}</b>\n"
        f"🎁 Joined by invite: <b>{joined}</b> (from <b>{inviters}</b> inviters)\n\n"
        f"<b>Top features, last 7 days</b>\n{top}",
        parse_mode=HTML,
    )


async def send_backup(application: Application, reason: str = "daily") -> int:
    """Copy the database, keep the newest few, and send it to every admin."""
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    target = users.backup_to(os.path.join(BACKUP_DIR, f"bloomora-{stamp}.db"))
    for old in sorted(glob.glob(os.path.join(BACKUP_DIR, "bloomora-*.db")))[:-BACKUP_KEEP]:
        try:
            os.remove(old)
        except OSError:
            pass
    sent = 0
    for admin_id in admin_ids():
        try:
            with open(target, "rb") as handle:
                await application.bot.send_document(
                    admin_id, handle, filename=os.path.basename(target),
                    caption=f"🗄 Bloomora backup ({reason})",
                )
            sent += 1
        except Exception:  # noqa: BLE001
            logger.exception("Could not send the backup to %s", admin_id)
    return sent


async def backup_loop(application: Application) -> None:
    while True:
        await asyncio.sleep(BACKUP_HOURS * 3600)
        try:
            await send_backup(application)
        except Exception:  # noqa: BLE001
            logger.exception("Backup failed")


async def backup_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    if not is_admin(update):
        await update.message.reply_text("🔒 /backup is only for the bot admin.")
        return
    sent = await send_backup(context.application, "manual")
    await update.message.reply_text(f"✅ Backup sent to {sent} admin(s).")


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
    elif data.startswith("pc:"):
        await send_card(update, context, data[3:], with_photo=True)
    elif data.startswith("ls:"):
        try:
            _, kind, page = data.split(":")
            await present_list(update, context, kind, int(page))
        except ValueError:
            await query.answer("That page is not available.", show_alert=True)
    elif data == "mx:shuffle":
        await shuffle_mix(update, context)
    elif data == "cp:card":
        await show_couple_styles(update, context)
    elif data.startswith("wd:"):
        await send_wedding_card(update, context, data[3:])
    elif data.startswith("cc:"):
        await send_couple_card(update, context, data[3:])
    elif data == "menu:photo":
        await show_photo_prompt(update, context)
    elif data == "menu:couple":
        await show_name_prompt(update, context, "couple")
    elif data == "menu:lovecard":
        await show_name_prompt(update, context, "lovecard")
    elif data == "menu:wedding":
        await show_name_prompt(update, context, "wedding")
    elif data in ("menu:tools", "menu:cards"):
        await query.answer()
        body = tr(lang, "tools_body" if data == "menu:tools" else "cards_body")
        title = tr(lang, "btn_tools" if data == "menu:tools" else "btn_cards")
        await edit(query, f"<b>{title}</b>\n{DIVIDER}\n{body}", tools_menu(lang) if data == "menu:tools" else cards_menu(lang))
    elif data == "menu:convert":
        await show_name_prompt(update, context, "convert")
    elif data == "menu:mix":
        await show_name_prompt(update, context, "mix")
    elif data == "menu:invite":
        await show_invite(update, context)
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
        context.user_data.pop("awaiting_photo", None)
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
    BotCommand("invite", "Invite friends, unlock premium cards"),
    BotCommand("myid", "Show your Telegram ID"),
]
ADMIN_COMMANDS = PUBLIC_COMMANDS + [
    BotCommand("stats", "Users count (admin)"),
    BotCommand("broadcast", "Send a post to all users (admin)"),
    BotCommand("backup", "Send the user database backup (admin)"),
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
    if admin_ids():
        application.create_task(backup_loop(application))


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
    application.add_handler(CommandHandler("invite", invite_command))
    application.add_handler(CommandHandler("backup", backup_command))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("broadcast", broadcast_command))
    application.add_handler(InlineQueryHandler(inline_query))
    application.add_handler(CallbackQueryHandler(handle_callback))
    application.add_handler(
        MessageHandler(filters.PHOTO | filters.Document.IMAGE, handle_photo)
    )
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_name)
    )
    application.add_error_handler(on_error)
    logger.info("Bloomora is starting.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
