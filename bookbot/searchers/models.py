"""Unified book search result."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BookResult:
    title: str
    authors: list[str] = field(default_factory=list)
    isbn: str = ""
    isbn_13: str = ""
    year: str = ""
    publisher: str = ""
    pages: int = 0
    language: str = ""
    source: str = ""  # which provider found this
    pdf_url: str = ""
    download_url: str = ""
    confidence: float = 0.0  # match confidence 0-1
    extra: dict = field(default_factory=dict)

    @property
    def display_title(self) -> str:
        if self.authors:
            return f"{self.title} - {', '.join(self.authors)}"
        return self.title

    def match_score(self, query: str) -> float:
        """Simple relevance scoring. Override with fuzzy matching if needed."""
        q = query.lower().strip()
        if self.isbn and q in self.isbn:
            return 1.0
        if q == self.title.lower().strip():
            return 0.95
        if q in self.title.lower():
            return 0.85
        for author in self.authors:
            if q in author.lower():
                return 0.7
        # partial word overlap
        q_words = set(q.split())
        t_words = set(self.title.lower().split())
        if not q_words:
            return 0.0
        overlap = len(q_words & t_words) / len(q_words)
        return overlap * 0.6
