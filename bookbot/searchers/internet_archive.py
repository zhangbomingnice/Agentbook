"""Internet Archive searcher - millions of free downloadable books."""

import requests
from typing import Optional
from .models import BookResult

IA_SEARCH = "https://archive.org/advancedsearch.php"
IA_DOWNLOAD = "https://archive.org/download"


def search(query: str, limit: int = 5, media_type: str = "texts") -> list[BookResult]:
    """Search Internet Archive for books with downloadable PDFs."""
    results = []
    solr = f'mediatype:"{media_type}" AND (title:("{query}") OR creator:("{query}"))'

    resp = requests.get(IA_SEARCH, params={
        "q": solr,
        "fl": "identifier,title,creator,year,language,format,downloads",
        "sort": "downloads desc",
        "rows": limit,
        "output": "json",
    }, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    for doc in data.get("response", {}).get("docs", []):
        identifier = doc.get("identifier", "")
        formats = doc.get("format", [])
        has_pdf = any("PDF" in f.upper() or "pdf" in f.lower() for f in formats)
        if not has_pdf:
            continue

        pdf_url = f"{IA_DOWNLOAD}/{identifier}/{identifier}.pdf"
        if not _check_url(pdf_url):
            pdf_url = ""

        title = doc.get("title", [identifier])[0] if isinstance(doc.get("title"), list) else doc.get("title", identifier)
        creators = doc.get("creator", [])
        if isinstance(creators, str):
            creators = [creators]

        results.append(BookResult(
            title=title,
            authors=creators[:2] if isinstance(creators, list) else [str(creators)],
            year=str(doc.get("year", ""))[:4],
            language=doc.get("language", [""])[0] if isinstance(doc.get("language"), list) else doc.get("language", ""),
            source="internet_archive",
            pdf_url=pdf_url,
            download_url=pdf_url,
            confidence=0.9 if has_pdf else 0.4,
            extra={"identifier": identifier, "downloads": doc.get("downloads", 0)},
        ))

    return results


def download(identifier: str, dest: str) -> str:
    """Download book PDF from Internet Archive."""
    import os
    url = f"{IA_DOWNLOAD}/{identifier}/{identifier}.pdf"
    resp = requests.get(url, stream=True, timeout=60)
    resp.raise_for_status()

    path = os.path.join(dest, f"{identifier}.pdf")
    with open(path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
    return path


def _check_url(url: str) -> bool:
    try:
        r = requests.head(url, timeout=5, allow_redirects=True)
        return r.status_code == 200
    except Exception:
        return False
