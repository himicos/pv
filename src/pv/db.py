"""SQLite backend for persistent prompt metrics storage."""

import os
import sqlite3
import stat
import time
from pathlib import Path

DB_PATH = Path(os.environ.get("PV_DATA_DIR", Path.home() / ".pv")) / "metrics.db"

_OWNER_ONLY_DIR = stat.S_IRWXU   # 0o700
_OWNER_ONLY_FILE = stat.S_IRUSR | stat.S_IWUSR  # 0o600


def _connect() -> sqlite3.Connection:
    db_dir = DB_PATH.parent
    db_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(db_dir, _OWNER_ONLY_DIR)

    conn = sqlite3.connect(str(DB_PATH), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp   REAL    NOT NULL,
            date_str    TEXT    NOT NULL,
            ttfk        REAL,            -- time to first keystroke (seconds)
            typing_dur  REAL,            -- total typing duration (seconds)
            total_time  REAL    NOT NULL, -- wall clock from prompt shown to send
            word_count  INTEGER NOT NULL,
            char_count  INTEGER NOT NULL,
            backspaces  INTEGER NOT NULL DEFAULT 0,
            pause_count INTEGER NOT NULL DEFAULT 0, -- pauses > 1s during typing
            wpm         REAL    NOT NULL,
            wps         REAL    NOT NULL,
            friction    REAL    NOT NULL DEFAULT 0, -- backspaces / char_count
            prompt_hash TEXT,            -- SHA-256 of prompt (not plaintext)
            backend     TEXT    DEFAULT 'claude'
        )
    """)
    conn.commit()

    # Lock down DB file permissions
    if DB_PATH.exists():
        os.chmod(DB_PATH, _OWNER_ONLY_FILE)

    return conn


def save_session(
    ttfk: float | None,
    typing_dur: float | None,
    total_time: float,
    word_count: int,
    char_count: int,
    backspaces: int,
    pause_count: int,
    wpm: float,
    wps: float,
    friction: float,
    prompt_text: str,
    backend: str = "claude",
    store_prompt: bool = False,
) -> int:
    import hashlib

    prompt_hash = hashlib.sha256(prompt_text.encode()).hexdigest()[:16]

    conn = _connect()
    try:
        now = time.time()
        cur = conn.execute(
            """INSERT INTO sessions
               (timestamp, date_str, ttfk, typing_dur, total_time, word_count,
                char_count, backspaces, pause_count, wpm, wps, friction,
                prompt_hash, backend)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                now,
                time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
                ttfk,
                typing_dur,
                total_time,
                word_count,
                char_count,
                backspaces,
                pause_count,
                wpm,
                wps,
                friction,
                prompt_hash,
                backend,
            ),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_sessions(days: int = 7, limit: int = 500) -> list[dict]:
    conn = _connect()
    try:
        cutoff = time.time() - days * 86400
        rows = conn.execute(
            "SELECT * FROM sessions WHERE timestamp >= ? ORDER BY timestamp DESC LIMIT ?",
            (cutoff, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_daily_aggregates(days: int = 30) -> list[dict]:
    conn = _connect()
    try:
        cutoff = time.time() - days * 86400
        rows = conn.execute(
            """SELECT
                   substr(date_str, 1, 10) AS day,
                   COUNT(*)                AS sessions,
                   AVG(wpm)                AS avg_wpm,
                   AVG(ttfk)               AS avg_ttfk,
                   AVG(friction)           AS avg_friction,
                   SUM(word_count)         AS total_words,
                   AVG(total_time)         AS avg_total_time
               FROM sessions
               WHERE timestamp >= ?
               GROUP BY day
               ORDER BY day""",
            (cutoff,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_hourly_aggregates(days: int = 14) -> list[dict]:
    conn = _connect()
    try:
        cutoff = time.time() - days * 86400
        rows = conn.execute(
            """SELECT
                   CAST(substr(date_str, 12, 2) AS INTEGER) AS hour,
                   COUNT(*)    AS sessions,
                   AVG(wpm)    AS avg_wpm,
                   AVG(ttfk)   AS avg_ttfk,
                   AVG(friction) AS avg_friction
               FROM sessions
               WHERE timestamp >= ?
               GROUP BY hour
               ORDER BY hour""",
            (cutoff,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
