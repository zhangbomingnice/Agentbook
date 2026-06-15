"""
会话管理 - 每用户独立上下文，10轮 / 24h 过期。
"""

import json
import logging
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

from bookbot.pipeline.states import ConversationState

logger = logging.getLogger("bookbot.session")

MAX_ROUNDS = 10
TTL_SECONDS = 86400  # 24h


@dataclass
class UserSession:
    user_id: str
    state: ConversationState = ConversationState.NEW
    messages: list[dict] = field(default_factory=list)
    round_count: int = 0
    last_active: float = field(default_factory=time.time)
    pending_book: Optional[dict] = None      # 待确认的书籍
    candidate_books: list[dict] = field(default_factory=list)
    greeted: bool = False
    delivered: bool = False

    def add_message(self, role: str, content: str):
        self.messages.append({"role": role, "content": content, "ts": time.time()})
        if len(self.messages) > MAX_ROUNDS * 2:
            self.messages = self.messages[-(MAX_ROUNDS * 2):]
        self.last_active = time.time()
        if role == "user":
            self.round_count += 1

    def is_expired(self) -> bool:
        return (time.time() - self.last_active) > TTL_SECONDS or self.round_count > MAX_ROUNDS

    def reset(self):
        self.state = ConversationState.NEW
        self.messages = []
        self.round_count = 0
        self.pending_book = None
        self.candidate_books = []
        self.greeted = False
        self.delivered = False
        self.last_active = time.time()


class SessionStore:
    """线程安全的会话存储."""

    def __init__(self, db_path: str = "data/sessions.db"):
        self.db_path = db_path
        self._locks: dict[str, threading.Lock] = {}
        self._global_lock = threading.Lock()
        self._init_db()

    def _get_lock(self, user_id: str) -> threading.Lock:
        with self._global_lock:
            if user_id not in self._locks:
                self._locks[user_id] = threading.Lock()
            return self._locks[user_id]

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sales_sessions (
                user_id TEXT PRIMARY KEY,
                state TEXT DEFAULT 'new',
                messages TEXT DEFAULT '[]',
                round_count INTEGER DEFAULT 0,
                last_active REAL,
                pending_book TEXT,
                candidate_books TEXT DEFAULT '[]',
                greeted INTEGER DEFAULT 0,
                delivered INTEGER DEFAULT 0
            )
        """)
        conn.commit()
        conn.close()

    def get(self, user_id: str) -> UserSession:
        with self._get_lock(user_id):
            conn = sqlite3.connect(self.db_path)
            row = conn.execute(
                "SELECT * FROM sales_sessions WHERE user_id = ?", (user_id,)
            ).fetchone()
            conn.close()

            if row:
                session = UserSession(
                    user_id=row[0],
                    state=ConversationState(row[1]),
                    messages=json.loads(row[2]),
                    round_count=row[3],
                    last_active=row[4],
                    pending_book=json.loads(row[5]) if row[5] else None,
                    candidate_books=json.loads(row[6]) if row[6] else [],
                    greeted=bool(row[7]),
                    delivered=bool(row[8]),
                )
                if session.is_expired():
                    session.reset()
                    self._save_unlocked(session)
                return session

            session = UserSession(user_id=user_id)
            self._save_unlocked(session)
            return session

    def save(self, session: UserSession):
        with self._get_lock(session.user_id):
            self._save_unlocked(session)

    def _save_unlocked(self, session: UserSession):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT OR REPLACE INTO sales_sessions
            (user_id, state, messages, round_count, last_active,
             pending_book, candidate_books, greeted, delivered)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session.user_id,
            session.state.value,
            json.dumps(session.messages, ensure_ascii=False),
            session.round_count,
            session.last_active,
            json.dumps(session.pending_book, ensure_ascii=False) if session.pending_book else None,
            json.dumps(session.candidate_books, ensure_ascii=False),
            int(session.greeted),
            int(session.delivered),
        ))
        conn.commit()
        conn.close()

    def cleanup_expired(self) -> int:
        cutoff = time.time() - TTL_SECONDS
        conn = sqlite3.connect(self.db_path)
        deleted = conn.execute(
            "DELETE FROM sales_sessions WHERE last_active < ?", (cutoff,)
        ).rowcount
        conn.commit()
        conn.close()
        if deleted:
            logger.info(f"Cleaned {deleted} expired sessions")
        return deleted
