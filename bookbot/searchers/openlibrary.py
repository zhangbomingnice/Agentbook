"""Open Library API searcher - free, no auth needed."""

import requests
from typing import Optional
from .models import BookResult

BASE = "https://openlibrary.org"


def search(query: str, limit: int = 5) -> list[BookResult]:
    """Search Open Library for books. Returns best matches."""
    results = []

    # 1. Search
    resp = requests.get(f"{BASE}/search.json", params={
        "q": query,
        "limit": limit,
        "fields": "key,title,author_name,first_publish_year,publisher,isbn,number_of_pages_median,language,edition_count"
    }, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    for doc in data.get("docs", []):
        isbn_list = doc.get("isbn", [])
        isbn = isbn_list[0] if isbn_list else ""
        isbn_13 = next((i for i in isbn_list if len(i) == 13), "")

        # Try to find a downloadable edition
        ol_key = doc.get("key", "").replace("/works/", "/works/")
        pdf_url = ""
        if ol_key:
            # Check if any edition has a digital copy
            editions_resp = requests.get(
                f"{BASE}{ol_key}/editions.json",
                params={"limit": 5},
                timeout=10
            )
            if editions_resp.ok:
                for ed in editions_resp.json().get("entries", []):
                    if ed.get("ocaid"):
                        pdf_url = f"https://archive.org/download/{ed['ocaid']}/{ed['ocaid']}_djvu.txt"
                        break

        confidence = 0.8 if isbn else 0.5
        if doc.get("author_name"):
            confidence += 0.1

        results.append(BookResult(
            title=doc.get("title", ""),
            authors=doc.get("author_name", [])[:3],
            isbn=isbn,
            isbn_13=isbn_13,
            year=str(doc.get("first_publish_year", "")),
            publisher=", ".join(doc.get("publisher", [])[:2]),
            pages=doc.get("number_of_pages_median", 0) or 0,
            language=doc.get("language", [""])[0] if doc.get("language") else "",
            source="openlibrary",
            pdf_url=pdf_url,
            confidence=min(confidence, 1.0),
            extra={"ol_id": doc.get("key", ""), "edition_count": doc.get("edition_count", 0)},
        ))

    return results


def get_by_isbn(isbn: str) -> Optional[BookResult]:
    """Look up a specific book by ISBN."""
    resp = requests.get(f"{BASE}/api/books", params={
        "bibkeys": f"ISBN:{isbn}",
        "format": "json",
        "jscmd": "data"
    }, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    key = f"ISBN:{isbn}"
    if key not in data:
        return None
    book = data[key]
    authors = [a["name"] for a in book.get("authors", [])]
    return BookResult(
        title=book.get("title", ""),
        authors=authors,
        isbn=isbn,
        year=str(book.get("publish_date", ""))[:4],
        publisher=", ".join([p["name"] for p in book.get("publishers", [])[:2]]),
        pages=book.get("number_of_pages", 0),
        source="openlibrary_isbn",
        confidence=1.0,
    )
