"""
Book Searcher - multi-provider book search orchestration.

Search pipeline:
1. Normalize query
2. Try ISBN lookup (fast path) if ISBN detected
3. Search providers in parallel
4. Deduplicate and rank results
5. Cache to memory
"""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from .models import BookResult
from .openlibrary import search as ol_search, get_by_isbn as ol_get_isbn
from .google_books import search as gb_search, get_by_isbn as gb_get_isbn
from .internet_archive import search as ia_search
from .zlibrary import search as zlib_search, HAS_PLAYWRIGHT

from ..config import (
    OPEN_LIBRARY_ENABLED, GOOGLE_BOOKS_API_KEY,
    INTERNET_ARCHIVE_ENABLED, ZLIBRARY_ENABLED,
    MAX_RETRIES, SEARCH_TIMEOUT,
)
from ..utils.helpers import extract_isbn, normalize_query


class BookSearcher:
    """Coordinates book search across multiple providers."""

    def __init__(self):
        self.providers = []
        if OPEN_LIBRARY_ENABLED:
            self.providers.append(("openlibrary", ol_search))
        if INTERNET_ARCHIVE_ENABLED:
            self.providers.append(("internet_archive", ia_search))
        if ZLIBRARY_ENABLED:
            self.providers.append(("zlibrary", zlib_search))
        # Google Books always available (no key needed for basic)
        self.providers.append(("google_books", lambda q, l: gb_search(q, l, GOOGLE_BOOKS_API_KEY)))

    def find(self, query: str, buyer_id: str = None) -> tuple[Optional[BookResult], list[BookResult], str]:
        """
        Find a book matching query.

        Returns: (best_match, all_results, search_path_used)
        search_path_used: one of "isbn", "single_provider:<name>", "multi_provider"
        """
        normalized = normalize_query(query)
        isbn = extract_isbn(query)

        # Fast path: ISBN lookup
        if isbn:
            result = self._isbn_lookup(isbn)
            if result:
                return result, [result], "isbn"

        # Multi-provider search
        all_results = self._multi_search(normalized)

        if not all_results:
            return None, [], "not_found"

        best = self._rank_results(all_results, normalized)

        path = "single_provider:" + best.source if len(all_results) == 1 else "multi_provider"
        return best, all_results, path

    def _isbn_lookup(self, isbn: str) -> Optional[BookResult]:
        """Direct ISBN lookup - fastest path."""
        # Google Books
        try:
            r = gb_get_isbn(isbn, GOOGLE_BOOKS_API_KEY)
            if r:
                r.confidence = 1.0
                return r
        except Exception:
            pass
        # Open Library
        try:
            r = ol_get_isbn(isbn)
            if r:
                r.confidence = 1.0
                return r
        except Exception:
            pass
        return None

    def _multi_search(self, query: str) -> list[BookResult]:
        """Search all providers in parallel, collect results."""
        all_results = []

        # Search providers with download first (fewer, faster)
        download_providers = [(n, f) for n, f in self.providers
                              if n in ("zlibrary", "internet_archive")]

        with ThreadPoolExecutor(max_workers=min(len(self.providers), 4)) as pool:
            futures = {
                pool.submit(fn, query, 3): name
                for name, fn in self.providers
            }
            for future in as_completed(futures):
                name = futures[future]
                try:
                    results = future.result(timeout=SEARCH_TIMEOUT)
                    if results:
                        all_results.extend(results)
                        print(f"[search] {name}: found {len(results)} results")
                except Exception as e:
                    print(f"[search] {name} error: {e}")

        return self._deduplicate(all_results)

    def _deduplicate(self, results: list[BookResult]) -> list[BookResult]:
        """Remove duplicates by ISBN or title similarity, keep best source."""
        seen = {}  # isbn_or_normalized_title -> BookResult (best confidence)
        for r in results:
            key = r.isbn.lower() if r.isbn else r.title.lower().strip()
            if key not in seen or r.confidence > seen[key].confidence:
                seen[key] = r
        return list(seen.values())

    def _rank_results(self, results: list[BookResult], query: str) -> BookResult:
        """Rank by: has_pdf_download > confidence > match_score > source_priority."""
        def sort_key(r: BookResult):
            has_dl = 1.0 if r.download_url or r.pdf_url else 0.0
            match = r.match_score(query)
            source_bonus = {"zlibrary": 3, "internet_archive": 2, "openlibrary": 1, "google_books": 0}.get(r.source, 0)
            return (has_dl, r.confidence, match, source_bonus)

        return sorted(results, key=sort_key, reverse=True)[0]
