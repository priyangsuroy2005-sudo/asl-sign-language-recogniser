import os
import sqlite3
from contextlib import closing
from datetime import datetime

DB_PATH = "data/app.db"


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _write(query, params=()):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            cur = conn.execute(query, params)
            return cur.lastrowid


def _read(query, params=()):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(query, params).fetchall()]


def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    _write("""
        CREATE TABLE IF NOT EXISTS recognitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,
            confidence REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    _write("""
        CREATE TABLE IF NOT EXISTS sentences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)


def log_recognition(label, confidence):
    return _write(
        "INSERT INTO recognitions (label, confidence, created_at) VALUES (?, ?, ?)",
        (label, float(confidence), _now()),
    )


def get_history(limit=50):
    return _read("SELECT * FROM recognitions ORDER BY id DESC LIMIT ?", (limit,))


def clear_history():
    _write("DELETE FROM recognitions")


def save_sentence(text):
    return _write(
        "INSERT INTO sentences (text, created_at) VALUES (?, ?)",
        (text, _now()),
    )


def get_sentences():
    return _read("SELECT * FROM sentences ORDER BY id DESC")


def delete_sentence(sentence_id):
    _write("DELETE FROM sentences WHERE id = ?", (sentence_id,))