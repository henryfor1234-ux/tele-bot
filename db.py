import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from app.config import DB_PATH

Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

@contextmanager
def db():
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA foreign_keys=ON")
        yield con
        con.commit()
    finally:
        con.close()

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS swiggy_tokens (
            telegram_id INTEGER PRIMARY KEY,
            token_ciphertext TEXT NOT NULL,
            expires_at INTEGER NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS oauth_states (
            state TEXT PRIMARY KEY,
            telegram_id INTEGER NOT NULL,
            verifier TEXT NOT NULL,
            expires_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS coupons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            code TEXT NOT NULL,
            kind TEXT NOT NULL,
            value REAL NOT NULL,
            min_order REAL NOT NULL DEFAULT 0,
            cap REAL,
            stack TEXT NOT NULL DEFAULT 'promo',
            expires_at TEXT,
            source TEXT NOT NULL,
            terms TEXT DEFAULT '',
            UNIQUE(platform, code)
        );
        """)

def save_oauth_state(state, telegram_id, verifier, expires_at):
    with db() as con:
        con.execute("DELETE FROM oauth_states WHERE expires_at < strftime('%s','now')")
        con.execute("INSERT OR REPLACE INTO oauth_states(state,telegram_id,verifier,expires_at) VALUES(?,?,?,?)",
                    (state, telegram_id, verifier, expires_at))

def consume_oauth_state(state):
    with db() as con:
        row = con.execute("SELECT * FROM oauth_states WHERE state=? AND expires_at>=strftime('%s','now')",
                          (state,)).fetchone()
        con.execute("DELETE FROM oauth_states WHERE state=?", (state,))
        return dict(row) if row else None

def save_swiggy_token(telegram_id, encrypted, expires_at):
    with db() as con:
        con.execute("""INSERT INTO swiggy_tokens(telegram_id,token_ciphertext,expires_at)
                       VALUES(?,?,?) ON CONFLICT(telegram_id) DO UPDATE SET
                       token_ciphertext=excluded.token_ciphertext,
                       expires_at=excluded.expires_at,updated_at=CURRENT_TIMESTAMP""",
                    (telegram_id, encrypted, expires_at))

def get_swiggy_token(telegram_id):
    with db() as con:
        row = con.execute("SELECT * FROM swiggy_tokens WHERE telegram_id=?", (telegram_id,)).fetchone()
        return dict(row) if row else None

def delete_swiggy_token(telegram_id):
    with db() as con:
        con.execute("DELETE FROM swiggy_tokens WHERE telegram_id=?", (telegram_id,))
