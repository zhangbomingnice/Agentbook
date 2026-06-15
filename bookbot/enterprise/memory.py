"""
User Session Memory - 短期记忆维护（用户隔离）

Features:
- 每个用户独立的对话上下文
- 最近 10 轮对话
- TTL 自动过期（默认 24h）
- 轻量级，基于 SQLite
"""

import json
import logging
import time
from dataclasses import dataclass, field, asdict
from typing import Optional

logger = logging.getLogger("bookbot.memory")


@dataclass
class UserContext:
    """单个用户的对话上下文。"""
    user_id: str
    messages: list[dict] = field(default_factory=list)  # [{"role": "user"/"assistant", "content": "...", "timestamp": float}]
    last_active: float = field(default_factory=time.time)
    search_count: int = 0
    purchase_count: int = 0
    preferences: dict = field(default_factory=dict)

    def add_message(self, role: str, content: str):
        """Add a message to context."""
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": time.time()
        })
        # Keep only last 10 messages
        if len(self.messages) > 10:
            self.messages = self.messages[-10:]
        self.last_active = time.time()

    def get_recent_context(self, n: int = 5) -> str:
        """Get recent conversation context for LLM."""
        recent = self.messages[-n:] if len(self.messages) > n else self.messages
        lines = []
        for msg in recent:
            role = "User" if msg["role"] == "user" else "Assistant"
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines)


class SessionMemory:
    """User session memory manager."""

    def __init__(self, db_path: str = "data/sessions.db"):
        import sqlite3
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                user_id TEXT PRIMARY KEY,
                messages TEXT DEFAULT '[]',
                last_active REAL,
                search_count INTEGER DEFAULT 0,
                purchase_count INTEGER DEFAULT 0,
                preferences TEXT DEFAULT '{}'
            )
        """)
        conn.commit()
        conn.close()

    def get_or_create(self, user_id: str) -> UserContext:
        """Get or create user context."""
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM user_sessions WHERE user_id = ?",
            (user_id,)
        )
        row = cursor.fetchone()
        conn.close()

        if row:
            return UserContext(
                user_id=row[0],
                messages=json.loads(row[1]),
                last_active=row[2],
                search_count=row[3],
                purchase_count=row[4],
                preferences=json.loads(row[5]) if row[5] else {}
            )

        return UserContext(user_id=user_id)

    def save(self, ctx: UserContext):
        """Save user context to database."""
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO user_sessions
            (user_id, messages, last_active, search_count, purchase_count, preferences)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            ctx.user_id,
            json.dumps(ctx.messages, ensure_ascii=False),
            ctx.last_active,
            ctx.search_count,
            ctx.purchase_count,
            json.dumps(ctx.preferences, ensure_ascii=False)
        ))
        conn.commit()
        conn.close()

    def add_message(self, user_id: str, role: str, content: str):
        """Add message and save."""
        ctx = self.get_or_create(user_id)
        ctx.add_message(role, content)
        self.save(ctx)

    def cleanup_expired(self, ttl_hours: int = 24):
        """Remove expired sessions."""
        import sqlite3
        cutoff = time.time() - (ttl_hours * 3600)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_sessions WHERE last_active < ?", (cutoff,))
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        logger.info(f"Cleaned up {deleted} expired sessions")
