"""
图书馆检索接口 - 关键词检索由 Python 执行，LLM 只负责提取关键词。

当前为 Stub 实现，等书单 AI 填充图书馆后替换 LibrarySearchProvider。
临时回退到多源网络搜索（BookSearcher）。
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger("bookbot.search_provider")


@dataclass
class BookCandidate:
    """统一书籍候选结构."""
    title: str
    authors: str = ""
    edition: str = ""
    isbn: str = ""
    publisher: str = ""
    year: str = ""
    pages: int = 0
    category: str = ""
    cover_url: str = ""
    pdf_url: str = ""
    source: str = ""
    book_id: str = ""  # 图书馆内部 ID

    def to_compact(self, index: int) -> dict:
        """极简格式，供 LLM 判别，减少 token."""
        return {
            "i": index,
            "t": self.title[:60],
            "a": self.authors[:30] if self.authors else "",
            "e": self.edition[:20] if self.edition else "",
            "p": self.publisher[:20] if self.publisher else "",
            "y": self.year,
            "isbn": self.isbn,
            "pg": self.pages,
        }

    def to_display(self) -> dict:
        """展示给买家的完整格式."""
        return {
            "title": self.title,
            "authors": self.authors,
            "edition": self.edition,
            "isbn": self.isbn,
            "publisher": self.publisher,
            "year": self.year,
            "pages": self.pages,
            "cover_url": self.cover_url,
            "pdf_url": self.pdf_url,
            "source": self.source,
            "book_id": self.book_id,
        }

    @classmethod
    def from_book_result(cls, r) -> "BookCandidate":
        return cls(
            title=r.title,
            authors=", ".join(r.authors) if r.authors else "",
            isbn=r.isbn,
            publisher=r.publisher,
            year=str(r.year) if r.year else "",
            pages=r.pages,
            pdf_url=r.pdf_url or r.download_url,
            source=r.source,
        )


class LibrarySearchProvider(ABC):
    """图书馆关键词检索接口 - 等书单 AI 填充后实现."""

    @abstractmethod
    def search_by_keywords(self, keywords: list[str], limit: int = 10) -> list[BookCandidate]:
        """用关键词列表检索图书馆，返回候选书籍."""
        ...

    @abstractmethod
    def get_pdf(self, book_id: str) -> Optional[str]:
        """根据 book_id 获取 PDF 本地路径或 URL."""
        ...


class StubLibrarySearch(LibrarySearchProvider):
    """占位实现 - 图书馆未建好时返回空."""

    def search_by_keywords(self, keywords: list[str], limit: int = 10) -> list[BookCandidate]:
        logger.debug(f"StubLibrarySearch: keywords={keywords}, library not ready")
        return []

    def get_pdf(self, book_id: str) -> Optional[str]:
        return None


class FallbackNetworkSearch(LibrarySearchProvider):
    """临时回退：用现有 BookSearcher 多源网络搜索."""

    def __init__(self):
        from bookbot.searchers import BookSearcher
        self._searcher = BookSearcher()

    def search_by_keywords(self, keywords: list[str], limit: int = 10) -> list[BookCandidate]:
        seen = {}
        for kw in keywords[:5]:
            _, results, _ = self._searcher.find(kw)
            for r in results:
                key = r.isbn or r.title.lower()
                if key not in seen:
                    seen[key] = BookCandidate.from_book_result(r)
        return list(seen.values())[:limit]

    def get_pdf(self, book_id: str) -> Optional[str]:
        return book_id if book_id.startswith("http") else None


class HybridSearchProvider(LibrarySearchProvider):
    """先查本地图书馆，没有结果再回退网络搜索."""

    def __init__(self, library: LibrarySearchProvider = None):
        self.library = library or StubLibrarySearch()
        self.fallback = FallbackNetworkSearch()

    def search_by_keywords(self, keywords: list[str], limit: int = 10) -> list[BookCandidate]:
        results = self.library.search_by_keywords(keywords, limit)
        if results:
            logger.info(f"Library hit: {len(results)} results for {keywords}")
            return results
        logger.info(f"Library miss, falling back to network for {keywords}")
        return self.fallback.search_by_keywords(keywords, limit)

    def get_pdf(self, book_id: str) -> Optional[str]:
        path = self.library.get_pdf(book_id)
        if path:
            return path
        return self.fallback.get_pdf(book_id)
