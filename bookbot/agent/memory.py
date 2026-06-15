"""Agent memory module - SQLite-based session and buyer memory."""

import json
import sqlite3
import time
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class BuyerProfile:
    buyer_id: str
    first_seen: float = field(default_factory=time.time)
    last_seen: float = field(default_factory=time.time)
    query_count: int = 0
    purchased_books: list = field(default_factory=list)
    preferences: dict = field(default_factory=dict)  # e.g. {"fields": ["cs"], "format": ["pdf"]}
    notes: str = ""


@dataclass
class SearchRecord:
    query: str
    timestamp: float
    result_count: int
    found_isbn: Optional[str] = None
    delivered: bool = False


class AgentMemory:
    """Persistent memory for the bookbot agent using SQLite."""

    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        cur = self._conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS buyers (
                buyer_id TEXT PRIMARY KEY,
                first_seen REAL,
                last_seen REAL,
                query_count INTEGER DEFAULT 0,
                purchased_books TEXT DEFAULT '[]',
                preferences TEXT DEFAULT '{}',
                notes TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS searches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                buyer_id TEXT,
                query TEXT,
                timestamp REAL,
                result_count INTEGER,
                found_isbn TEXT,
                delivered INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                buyer_id TEXT,
                isbn TEXT,
                title TEXT,
                price REAL,
                timestamp REAL,
                status TEXT DEFAULT 'pending'  -- pending/delivered/completed/cancelled
            );
            CREATE TABLE IF NOT EXISTS knowledge (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at REAL
            );
            CREATE INDEX IF NOT EXISTS idx_searches_buyer ON searches(buyer_id);
            CREATE INDEX IF NOT EXISTS idx_transactions_buyer ON transactions(buyer_id);
        """)
        self._conn.commit()

    # ── Buyer ──
    def record_buyer(self, buyer_id: str, query: str = "") -> BuyerProfile:
        """Record buyer interaction, return profile."""
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM buyers WHERE buyer_id=?", (buyer_id,))
        row = cur.fetchone()

        if row:
            cur.execute(
                "UPDATE buyers SET last_seen=?, query_count=query_count+1 WHERE buyer_id=?",
                (time.time(), buyer_id)
            )
        else:
            cur.execute(
                "INSERT INTO buyers (buyer_id, first_seen, last_seen, query_count) VALUES (?, ?, ?, 1)",
                (buyer_id, time.time(), time.time())
            )
        self._conn.commit()
        return self.get_buyer(buyer_id)

    def get_buyer(self, buyer_id: str) -> BuyerProfile:
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM buyers WHERE buyer_id=?", (buyer_id,))
        row = cur.fetchone()
        if not row:
            return BuyerProfile(buyer_id=buyer_id)
        return BuyerProfile(
            buyer_id=row["buyer_id"],
            first_seen=row["first_seen"],
            last_seen=row["last_seen"],
            query_count=row["query_count"],
            purchased_books=json.loads(row["purchased_books"]),
            preferences=json.loads(row["preferences"]),
            notes=row["notes"],
        )

    def update_preferences(self, buyer_id: str, **kwargs):
        profile = self.get_buyer(buyer_id)
        profile.preferences.update(kwargs)
        cur = self._conn.cursor()
        cur.execute(
            "UPDATE buyers SET preferences=? WHERE buyer_id=?",
            (json.dumps(profile.preferences), buyer_id)
        )
        self._conn.commit()

    def add_purchase(self, buyer_id: str, isbn: str, title: str, price: float):
        profile = self.get_buyer(buyer_id)
        profile.purchased_books.append({"isbn": isbn, "title": title, "price": price, "time": time.time()})
        cur = self._conn.cursor()
        cur.execute(
            "UPDATE buyers SET purchased_books=? WHERE buyer_id=?",
            (json.dumps(profile.purchased_books), buyer_id)
        )
        self._conn.commit()

    # ── Search History ──
    def record_search(self, buyer_id: str, query: str, result_count: int,
                      found_isbn: str = None, delivered: bool = False):
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO searches (buyer_id, query, timestamp, result_count, found_isbn, delivered) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (buyer_id, query, time.time(), result_count, found_isbn, int(delivered))
        )
        self._conn.commit()

    def get_search_history(self, buyer_id: str, limit: int = 20) -> list:
        cur = self._conn.cursor()
        cur.execute(
            "SELECT * FROM searches WHERE buyer_id=? ORDER BY timestamp DESC LIMIT ?",
            (buyer_id, limit)
        )
        return [dict(r) for r in cur.fetchall()]

    def failed_searches(self, buyer_id: str, query: str) -> bool:
        """Check if same query was searched before with 0 results."""
        cur = self._conn.cursor()
        cur.execute(
            "SELECT COUNT(*) as cnt FROM searches WHERE buyer_id=? AND query=? AND result_count=0",
            (buyer_id, query)
        )
        return cur.fetchone()["cnt"] > 0

    # ── Transactions ──
    def record_transaction(self, buyer_id: str, isbn: str, title: str, price: float, status: str = "pending"):
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO transactions (buyer_id, isbn, title, price, timestamp, status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (buyer_id, isbn, title, price, time.time(), status)
        )
        self._conn.commit()

    # ── Knowledge ──
    def set_knowledge(self, key: str, value: str):
        cur = self._conn.cursor()
        cur.execute(
            "INSERT OR REPLACE INTO knowledge (key, value, updated_at) VALUES (?, ?, ?)",
            (key, value, time.time())
        )
        self._conn.commit()

    def get_knowledge(self, key: str, default: str = "") -> str:
        cur = self._conn.cursor()
        cur.execute("SELECT value FROM knowledge WHERE key=?", (key,))
        row = cur.fetchone()
        return row["value"] if row else default

    def close(self):
        self._conn.close()
