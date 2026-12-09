"""Persistent conversation + visitor memory in SQLite (L5)....

Two memory layers live in one database file:
  * Session state (short-term): focus exhibit, last result list, pending clarifying question, turn log.
  * Visitor profile (long-term): interests (explicit = stated, inferred = from questions) and visited exhibits.
    The profile survives across sessions, so a returning visitor is recognised.
"""
from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS visitors (visitor_id TEXT PRIMARY KEY, created_at REAL, last_seen REAL);
CREATE TABLE IF NOT EXISTS interests (
    visitor_id TEXT, topic TEXT, weight REAL, source TEXT, updated_at REAL,
    PRIMARY KEY (visitor_id, topic));
CREATE TABLE IF NOT EXISTS visited (
    visitor_id TEXT, exhibit_id TEXT, ts REAL, PRIMARY KEY (visitor_id, exhibit_id));
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY, visitor_id TEXT, focus_id TEXT, last_results TEXT,
    pending TEXT, started_at REAL);
CREATE TABLE IF NOT EXISTS turns (
    id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, turn_no INTEGER,
    role TEXT, text TEXT, intent TEXT, ts REAL);
"""


class MemoryStore:
    def __init__(self, db_path):
        if str(db_path) != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(db_path))
        self.db.executescript(SCHEMA)

    # ------------------------------------------------ visitor profile (long-term)
    def ensure_visitor(self, visitor_id: str) -> None:
        now = time.time()
        self.db.execute("INSERT OR IGNORE INTO visitors (visitor_id, created_at, last_seen) VALUES (?,?,?)",
                        (visitor_id, now, now))
        self.db.execute("UPDATE visitors SET last_seen=? WHERE visitor_id=?", (now, visitor_id))
        self.db.commit()

    def add_interest(self, visitor_id: str, topic: str, weight: float = 1.0, source: str = "explicit") -> None:
        """Insert a topic, or strengthen it if it already exists. An explicit statement always wins over inference."""
        topic = topic.strip().lower()
        self.db.execute(
            """INSERT INTO interests VALUES (?,?,?,?,?)
               ON CONFLICT(visitor_id, topic) DO UPDATE SET
                 weight = weight + excluded.weight,
                 source = CASE WHEN excluded.source = 'explicit' THEN 'explicit' ELSE source END,
                 updated_at = excluded.updated_at""",
            (visitor_id, topic, weight, source, time.time()))
        self.db.commit()

    def get_interests(self, visitor_id: str) -> list[dict]:
        rows = self.db.execute(
            "SELECT topic, weight, source FROM interests WHERE visitor_id=? ORDER BY weight DESC, updated_at DESC",
            (visitor_id,)).fetchall()
        return [{"topic": t, "weight": w, "source": s} for t, w, s in rows]

    def mark_visited(self, visitor_id: str, exhibit_id: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO visited VALUES (?,?,?)", (visitor_id, exhibit_id, time.time()))
        self.db.commit()

    def get_visited(self, visitor_id: str) -> list[str]:
        rows = self.db.execute("SELECT exhibit_id FROM visited WHERE visitor_id=? ORDER BY ts", (visitor_id,))
        return [r[0] for r in rows]

    def forget_visitor(self, visitor_id: str) -> None:
        for table in ("interests", "visited"):
            self.db.execute(f"DELETE FROM {table} WHERE visitor_id=?", (visitor_id,))
        self.db.commit()

    # ------------------------------------------------ session state (short-term)
    def get_state(self, session_id: str, visitor_id: str) -> dict:
        row = self.db.execute("SELECT focus_id, last_results, pending FROM sessions WHERE session_id=?",
                              (session_id,)).fetchone()
        if row is None:
            self.db.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?)",
                            (session_id, visitor_id, None, "[]", None, time.time()))
            self.db.commit()
            return {"focus_id": None, "last_results": [], "pending": None}
        return {"focus_id": row[0], "last_results": json.loads(row[1] or "[]"), "pending": row[2]}

    def set_state(self, session_id: str, visitor_id: str, state: dict) -> None:
        self.db.execute("UPDATE sessions SET focus_id=?, last_results=?, pending=?, visitor_id=? WHERE session_id=?",
                        (state["focus_id"], json.dumps(state["last_results"]), state["pending"], visitor_id, session_id))
        self.db.commit()

    # ------------------------------------------------ turn log
    def log_turn(self, session_id: str, turn_no: int, role: str, text: str, intent: str | None = None) -> None:
        self.db.execute("INSERT INTO turns (session_id, turn_no, role, text, intent, ts) VALUES (?,?,?,?,?,?)",
                        (session_id, turn_no, role, text, intent, time.time()))
        self.db.commit()
