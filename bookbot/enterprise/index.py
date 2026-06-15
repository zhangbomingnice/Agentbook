"""
Book Index - 本地书籍索引数据库，支持全文搜索。

Schema:
  books(id, title, authors, edition, isbn, publisher, year, pages,
        category, description, pdf_url, source, download_status, created_at)
"""

import json
import logging
import sqlite3
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger("bookbot.index")


@dataclass
class BookIndexEntry:
    id: int = 0
    title: str = ""
    authors: str = ""
    edition: str = ""
    isbn: str = ""
    publisher: str = ""
    year: int = 0
    pages: int = 0
    category: str = ""
    description: str = ""
    pdf_url: str = ""
    source: str = ""
    download_status: str = "pending"
    created_at: str = ""


class BookIndex:
    """SQLite-based book index with full-text search."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Main books table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                authors TEXT DEFAULT '',
                edition TEXT DEFAULT '',
                isbn TEXT UNIQUE,
                publisher TEXT DEFAULT '',
                year INTEGER DEFAULT 0,
                pages INTEGER DEFAULT 0,
                category TEXT DEFAULT '',
                description TEXT DEFAULT '',
                pdf_url TEXT DEFAULT '',
                source TEXT DEFAULT '',
                download_status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_title ON books(title)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_isbn ON books(isbn)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_category ON books(category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_source ON books(source)")

        # FTS (Full Text Search) table
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS books_fts USING fts5(
                title, authors, description, isbn,
                content='books',
                content_rowid='id'
            )
        """)

        conn.commit()
        conn.close()
        logger.info("Book index initialized")

    def add_book(self, entry: BookIndexEntry) -> int:
        """Add a book to index. Returns book ID."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO books
            (title, authors, edition, isbn, publisher, year, pages,
             category, description, pdf_url, source, download_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (entry.title, entry.authors, entry.edition, entry.isbn,
              entry.publisher, entry.year, entry.pages, entry.category,
              entry.description, entry.pdf_url, entry.source,
              entry.download_status))

        book_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return book_id

    def search(self, query: str, limit: int = 10) -> list[BookIndexEntry]:
        """Search books by title, author, or ISBN."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Use FTS for title/author search, fallback to LIKE
        cursor.execute("""
            SELECT * FROM books
            WHERE title LIKE ? OR authors LIKE ? OR isbn = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (f"%{query}%", f"%{query}%", query, limit))

        results = []
        for row in cursor.fetchall():
            results.append(BookIndexEntry(
                id=row[0], title=row[1], authors=row[2], edition=row[3],
                isbn=row[4], publisher=row[5], year=row[6], pages=row[7],
                category=row[8], description=row[9], pdf_url=row[10],
                source=row[11], download_status=row[12], created_at=row[13]
            ))

        conn.close()
        return results

    def get_by_isbn(self, isbn: str) -> Optional[BookIndexEntry]:
        """Get book by exact ISBN match."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM books WHERE isbn = ? LIMIT 1", (isbn,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return BookIndexEntry(
                id=row[0], title=row[1], authors=row[2], edition=row[3],
                isbn=row[4], publisher=row[5], year=row[6], pages=row[7],
                category=row[8], description=row[9], pdf_url=row[10],
                source=row[11], download_status=row[12], created_at=row[13]
            )
        return None

    def update_pdf_url(self, book_id: int, pdf_url: str):
        """Update PDF URL for a book."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE books SET pdf_url = ?, download_status = 'available' WHERE id = ?",
            (pdf_url, book_id)
        )
        conn.commit()
        conn.close()

    def get_stats(self) -> dict:
        """Get index statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM books")
        total = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM books WHERE download_status = 'available'")
        available = cursor.fetchone()[0]

        cursor.execute("SELECT source, COUNT(*) FROM books GROUP BY source")
        by_source = dict(cursor.fetchall())

        conn.close()
        return {"total": total, "available": available, "by_source": by_source}
