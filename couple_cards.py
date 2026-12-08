"""Couple love cards (4 colours) and wedding invitations (2). See art_cards.py."""

import art_cards

COUPLE_STYLES = {key: {"label": spec["label"]} for key, spec in art_cards.LOVE.items()}
WEDDING_STYLES = {key: {"label": spec["label"]} for key, spec in art_cards.WEDDING.items()}


def render_couple_card(first: str, second: str, style: str = "gold") -> bytes:
    return art_cards.render_love_card(first, second, style)


def render_couple_collage(first: str, second: str) -> bytes:
    return art_cards.love_collage(first, second)


def render_wedding_card(first: str, second: str, style: str = "gold", date: str | None = None) -> bytes:
    return art_cards.render_wedding_card(first, second, style, date)


def render_wedding_collage(first: str, second: str, date: str | None = None) -> bytes:
    return art_cards.wedding_collage(first, second, date)
