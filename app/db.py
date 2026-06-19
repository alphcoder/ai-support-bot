import sqlite3
from datetime import datetime


class Database:
    def __init__(self, path: str = "data/bot.db"):
        self.path = path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        conn = self._get_conn()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                rating TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE INDEX IF NOT EXISTS idx_messages_user ON messages(user_id);
        """)
        conn.commit()
        conn.close()

    def save_message(self, user_id: int, role: str, content: str):
        conn = self._get_conn()
        conn.execute(
            "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
            (user_id, role, content),
        )
        conn.commit()
        conn.close()

    def get_history(self, user_id: int, limit: int = 10) -> list[dict]:
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE user_id = ? "
            "ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        conn.close()
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    def clear_history(self, user_id: int):
        conn = self._get_conn()
        conn.execute("DELETE FROM messages WHERE user_id = ?", (user_id,))
        conn.commit()
        conn.close()

    def save_rating(self, user_id: int, rating: str):
        conn = self._get_conn()
        conn.execute(
            "INSERT INTO ratings (user_id, rating) VALUES (?, ?)",
            (user_id, rating),
        )
        conn.commit()
        conn.close()

    def get_user_stats(self, user_id: int) -> dict:
        conn = self._get_conn()
        msg_count = conn.execute(
            "SELECT COUNT(*) as c FROM messages WHERE user_id = ? AND role = 'user'",
            (user_id,),
        ).fetchone()["c"]
        session_count = conn.execute(
            "SELECT COUNT(DISTINCT date(created_at)) as c FROM messages WHERE user_id = ?",
            (user_id,),
        ).fetchone()["c"]
        conn.close()
        return {"messages": msg_count, "sessions": session_count}
