"""Tiny SQLite store of everyone who has used the bot (for broadcasts)."""

import os
import sqlite3
import time
from contextlib import closing

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "bloomora.db"))


def _connect(path: str | None = None) -> sqlite3.Connection:
    return sqlite3.connect(path or DB_PATH)


def init_db(path: str | None = None) -> None:
    with closing(_connect(path)) as db, db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                joined REAL NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                language TEXT NOT NULL DEFAULT 'en'
            )"""
        )
        columns = {row[1] for row in db.execute("PRAGMA table_info(users)")}
        if "language" not in columns:  # database made by an older version
            db.execute("ALTER TABLE users ADD COLUMN language TEXT NOT NULL DEFAULT 'en'")
        if "referred_by" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN referred_by INTEGER")
        db.execute(
            """CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                feature TEXT NOT NULL,
                ts REAL NOT NULL
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                added REAL NOT NULL,
                UNIQUE(user_id, text)
            )"""
        )


def add_user(
    user_id: int,
    first_name: str | None = None,
    username: str | None = None,
    path: str | None = None,
) -> bool:
    """Insert a user, or refresh their details and mark them active again.

    Returns True when this is the first time we see the user.
    """
    with closing(_connect(path)) as db, db:
        is_new = db.execute(
            "SELECT 1 FROM users WHERE user_id = ?", (user_id,)
        ).fetchone() is None
        db.execute(
            """INSERT INTO users (user_id, first_name, username, joined)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET
                 first_name = excluded.first_name,
                 username = excluded.username,
                 active = 1""",
            (user_id, first_name, username, time.time()),
        )
    return is_new


def deactivate_user(user_id: int, path: str | None = None) -> None:
    with closing(_connect(path)) as db, db:
        db.execute("UPDATE users SET active = 0 WHERE user_id = ?", (user_id,))


def active_user_ids(path: str | None = None) -> list[int]:
    with closing(_connect(path)) as db:
        rows = db.execute(
            "SELECT user_id FROM users WHERE active = 1 ORDER BY joined"
        ).fetchall()
    return [row[0] for row in rows]


def counts(path: str | None = None) -> tuple[int, int]:
    """Return (active users, all users ever seen)."""
    with closing(_connect(path)) as db:
        active, total = db.execute(
            "SELECT COALESCE(SUM(active), 0), COUNT(*) FROM users"
        ).fetchone()
    return int(active), int(total)


# ----------------------------------------------------------------------------
# Language
# ----------------------------------------------------------------------------

LANGUAGES = ("en", "hi")


def get_language(user_id: int, path: str | None = None) -> str:
    with closing(_connect(path)) as db:
        row = db.execute(
            "SELECT language FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return row[0] if row and row[0] in LANGUAGES else "en"


def set_language(user_id: int, language: str, path: str | None = None) -> None:
    if language not in LANGUAGES:
        raise ValueError(language)
    with closing(_connect(path)) as db, db:
        db.execute(
            "UPDATE users SET language = ? WHERE user_id = ?", (language, user_id)
        )


# ----------------------------------------------------------------------------
# Favourites
# ----------------------------------------------------------------------------

MAX_FAVORITES = 100


def add_favorite(user_id: int, text: str, path: str | None = None) -> bool:
    """Save a design. Returns False if it was already saved."""
    with closing(_connect(path)) as db, db:
        cursor = db.execute(
            "INSERT OR IGNORE INTO favorites (user_id, text, added) VALUES (?, ?, ?)",
            (user_id, text, time.time()),
        )
        added = cursor.rowcount > 0
        # keep only the newest MAX_FAVORITES per user
        db.execute(
            """DELETE FROM favorites WHERE user_id = ? AND id NOT IN (
                   SELECT id FROM favorites WHERE user_id = ?
                   ORDER BY id DESC LIMIT ?)""",
            (user_id, user_id, MAX_FAVORITES),
        )
    return added


def list_favorites(user_id: int, path: str | None = None) -> list[str]:
    with closing(_connect(path)) as db:
        rows = db.execute(
            "SELECT text FROM favorites WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
    return [row[0] for row in rows]


def clear_favorites(user_id: int, path: str | None = None) -> None:
    with closing(_connect(path)) as db, db:
        db.execute("DELETE FROM favorites WHERE user_id = ?", (user_id,))


# ----------------------------------------------------------------------------
# Invites (referrals)
# ----------------------------------------------------------------------------


def set_referrer(user_id: int, referrer_id: int, path: str | None = None) -> bool:
    """Remember who invited a user. Only once, never yourself, only real users."""
    if user_id == referrer_id:
        return False
    with closing(_connect(path)) as db, db:
        known = db.execute(
            "SELECT 1 FROM users WHERE user_id = ?", (referrer_id,)
        ).fetchone()
        if not known:
            return False
        cursor = db.execute(
            "UPDATE users SET referred_by = ? WHERE user_id = ? AND referred_by IS NULL",
            (referrer_id, user_id),
        )
        return cursor.rowcount > 0


def referral_count(user_id: int, path: str | None = None) -> int:
    with closing(_connect(path)) as db:
        return int(
            db.execute(
                "SELECT COUNT(*) FROM users WHERE referred_by = ?", (user_id,)
            ).fetchone()[0]
        )


# ----------------------------------------------------------------------------
# Usage events and admin statistics
# ----------------------------------------------------------------------------


def log_event(user_id: int, feature: str, path: str | None = None) -> None:
    with closing(_connect(path)) as db, db:
        db.execute(
            "INSERT INTO events (user_id, feature, ts) VALUES (?, ?, ?)",
            (user_id, feature, time.time()),
        )


def top_features(days: int = 7, limit: int = 8, path: str | None = None) -> list[tuple[str, int]]:
    since = time.time() - days * 86400
    with closing(_connect(path)) as db:
        rows = db.execute(
            """SELECT feature, COUNT(*) AS n FROM events WHERE ts >= ?
               GROUP BY feature ORDER BY n DESC LIMIT ?""",
            (since, limit),
        ).fetchall()
    return [(row[0], int(row[1])) for row in rows]


def new_users_since(seconds: float, path: str | None = None) -> int:
    with closing(_connect(path)) as db:
        return int(
            db.execute(
                "SELECT COUNT(*) FROM users WHERE joined >= ?", (time.time() - seconds,)
            ).fetchone()[0]
        )


def active_users_since(seconds: float, path: str | None = None) -> int:
    with closing(_connect(path)) as db:
        return int(
            db.execute(
                "SELECT COUNT(DISTINCT user_id) FROM events WHERE ts >= ?",
                (time.time() - seconds,),
            ).fetchone()[0]
        )


def language_counts(path: str | None = None) -> dict[str, int]:
    with closing(_connect(path)) as db:
        rows = db.execute(
            "SELECT language, COUNT(*) FROM users WHERE active = 1 GROUP BY language"
        ).fetchall()
    return {row[0]: int(row[1]) for row in rows}


def invite_totals(path: str | None = None) -> tuple[int, int]:
    """(users who joined through an invite, users who invited at least one)."""
    with closing(_connect(path)) as db:
        joined, inviters = db.execute(
            "SELECT COUNT(*), COUNT(DISTINCT referred_by) FROM users WHERE referred_by IS NOT NULL"
        ).fetchone()
    return int(joined), int(inviters)


# ----------------------------------------------------------------------------
# Backup
# ----------------------------------------------------------------------------


def backup_to(target: str, path: str | None = None) -> str:
    """Write a consistent copy of the database (safe while the bot is running)."""
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with closing(_connect(path)) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
    return target
