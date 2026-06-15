"""Google Books API searcher - free tier, 1000 req/day, no key optional."""

import requests
from typing import Optional
from .models import BookResult


def search(query: str, limit: int = 5, api_key: str = "") -> list[BookResult]:
    """Search Google Books API."""
    results = []
    params = {"q": query, "maxResults": limit}
    if api_key:
        params["key"] = api_key

    resp = requests.get("https://www.googleapis.com/books/v1/volumes", params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    for item in data.get("items", []):
        info = item.get("volumeInfo", {})
        isbn = ""
        isbn_13 = ""
        for identifier in info.get("industryIdentifiers", []):
            if identifier["type"] == "ISBN_13":
                isbn_13 = identifier["identifier"]
            elif identifier["type"] == "ISBN_10":
                isbn = identifier["identifier"]

        # Check for free/downloadable versions
        access = item.get("accessInfo", {})
        pdf_link = ""
        if access.get("accessViewStatus") == "FULL_PUBLIC_DOMAIN":
            pdf_link = access.get("pdf", {}).get("downloadLink", "")

        results.append(BookResult(
            title=info.get("title", ""),
            authors=info.get("authors", [])[:3],
            isbn=isbn,
            isbn_13=isbn_13,
            year=str(info.get("publishedDate", ""))[:4],
            publisher=info.get("publisher", ""),
            pages=info.get("pageCount", 0) or 0,
            language=info.get("language", ""),
            source="google_books",
            pdf_url=pdf_link,
            confidence=0.7 if isbn else 0.4,
            extra={
                "description": info.get("description", "")[:200],
                "categories": info.get("categories", []),
                "preview": info.get("previewLink", ""),
            },
        ))

    return results


def get_by_isbn(isbn: str, api_key: str = "") -> Optional[BookResult]:
    """Look up book by ISBN."""
    return search(f"isbn:{isbn}", limit=1, api_key=api_key)[0] if search(f"isbn:{isbn}", limit=1, api_key=api_key) else None
