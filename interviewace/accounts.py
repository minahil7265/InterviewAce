"""Local accounts and chat-thread titles (SQLite). Passwords are salted scrypt hashes."""
from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
import time
import uuid

from interviewace.config import APP_DB

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, pw TEXT NOT NULL, created REAL);
CREATE TABLE IF NOT EXISTS threads (user_id TEXT, thread_id TEXT, title TEXT, updated REAL, PRIMARY KEY (user_id, thread_id));
"""


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(APP_DB)
    con.executescript(_SCHEMA)
    return con


def _hash(pw: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    return salt.hex() + "$" + hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def sign_up(username: str, password: str) -> str:
    username = username.strip().lower()
    if not (3 <= len(username) <= 30) or not username.replace("_", "").isalnum():
        raise ValueError("Username must be 3-30 letters, digits or _.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    uid = uuid.uuid4().hex
    with _db() as con:
        try:
            con.execute("INSERT INTO users VALUES (?,?,?,?)", (uid, username, _hash(password), time.time()))
        except sqlite3.IntegrityError:
            raise ValueError("That username is taken.") from None
    return uid


def sign_in(username: str, password: str) -> str | None:
    with _db() as con:
        row = con.execute("SELECT id, pw FROM users WHERE username=?", (username.strip().lower(),)).fetchone()
    if not row:
        return None
    salt_hex, _ = row[1].split("$")
    return row[0] if hmac.compare_digest(_hash(password, bytes.fromhex(salt_hex)), row[1]) else None


def touch_thread(user_id: str, thread_id: str, title: str) -> None:
    with _db() as con:
        con.execute("INSERT INTO threads VALUES (?,?,?,?) ON CONFLICT(user_id, thread_id) DO UPDATE SET updated=excluded.updated",
                    (user_id, thread_id, title[:50], time.time()))


def list_threads(user_id: str) -> list[dict]:
    with _db() as con:
        rows = con.execute("SELECT thread_id, title, updated FROM threads WHERE user_id=? ORDER BY updated DESC", (user_id,)).fetchall()
    return [{"thread_id": r[0], "title": r[1], "updated": r[2]} for r in rows]


def new_thread_id() -> str:
    return "chat-" + uuid.uuid4().hex[:8]
