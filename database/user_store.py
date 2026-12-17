import json
import os
import sqlite3
from typing import Any, Dict, Optional

DB_PATH = os.getenv("SQLITE_DB_PATH", "database/tripwise.db")


def _get_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_user_tables() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_preferences (
                user_id INTEGER PRIMARY KEY,
                preferences_json TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()


def create_user(email: str, full_name: str, password_hash: str) -> Dict[str, Any]:
    init_user_tables()
    with _get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO users (email, full_name, password_hash) VALUES (?, ?, ?)",
            (email.lower().strip(), full_name.strip(), password_hash),
        )
        conn.commit()
        user_id = cur.lastrowid
    return {"id": user_id, "email": email.lower().strip(), "full_name": full_name.strip()}


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    init_user_tables()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, email, full_name, password_hash FROM users WHERE email = ?",
            (email.lower().strip(),),
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    init_user_tables()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, email, full_name FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def save_user_preferences(user_id: int, preferences: Dict[str, Any]) -> None:
    init_user_tables()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_preferences (user_id, preferences_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                preferences_json = excluded.preferences_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, json.dumps(preferences)),
        )
        conn.commit()


def get_user_preferences(user_id: int) -> Dict[str, Any]:
    init_user_tables()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT preferences_json FROM user_preferences WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return json.loads(row["preferences_json"]) if row else {}