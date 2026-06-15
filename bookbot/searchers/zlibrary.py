"""Z-Library scraper - uses browser automation to bypass Cloudflare."""

import time
import re
from typing import Optional
from urllib.parse import quote_plus

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

from .models import BookResult

ZLIB_SEARCH_URL = "https://zlibrary.to/s/{}"
ZLIB_MIRRORS = [
    "https://zlibrary.to",
    "https://1lib.dev",
    "https://go-to-zlibrary.se",
]


def search(query: str, limit: int = 3, headless: bool = True) -> list[BookResult]:
    """Search Z-Library for books. Uses Playwright to bypass Cloudflare."""
    if not HAS_PLAYWRIGHT:
        raise RuntimeError("playwright not installed. Run: pip install playwright && playwright install chromium")

    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for mirror in ZLIB_MIRRORS:
            try:
                url = f"{mirror}/s/{quote_plus(query)}/?languages%5B0%5D=english&extensions%5B0%5D=pdf"
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(3000)  # let JS render

                # Scrape result items
                items = page.query_selector_all(".resItemBox, .bookRow, [data-testid='book-row']")
                if not items:
                    # Try alternative selectors
                    items = page.query_selector_all("[class*='result'], [class*='bookItem']")

                for item in items[:limit]:
                    try:
                        title_el = item.query_selector("h3 a, .title a, a[title]")
                        title = title_el.inner_text() if title_el else ""
                        title = title_el.get_attribute("title") if title_el and not title else title

                        authors_el = item.query_selector(".author, .authors a")
                        authors = authors_el.inner_text().split(",") if authors_el else []

                        # Get download link
                        dl_el = item.query_selector("a[href*='/dl/'], a.btn-download, .download")
                        dl_href = dl_el.get_attribute("href") if dl_el else ""
                        if not dl_href:
                            dl_el = item.query_selector("a[href*='download']")
                            dl_href = dl_el.get_attribute("href") if dl_el else ""

                        # Get ISBN if visible
                        isbn = ""
                        text = item.inner_text()
                        isbn_match = re.search(r'(?:ISBN[-:]?\s*)?(\d{13}|\d{9}[\dXx])', text)
                        if isbn_match:
                            isbn = isbn_match.group(1)

                        # Get file info (pages, size, year)
                        pages = 0
                        pages_match = re.search(r'(\d+)\s*pages?', text, re.IGNORECASE)
                        if pages_match:
                            pages = int(pages_match.group(1))

                        results.append(BookResult(
                            title=title.strip(),
                            authors=[a.strip() for a in authors[:3]],
                            isbn=isbn,
                            pages=pages,
                            source="zlibrary",
                            download_url=dl_href,
                            pdf_url=dl_href,
                            confidence=0.95,
                            extra={"mirror": mirror},
                        ))
                    except Exception:
                        continue

                if results:
                    break  # success on this mirror, no need to try others

            except Exception as e:
                print(f"[zlibrary] mirror {mirror} failed: {e}")
                context.close()
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
                )
                page = context.new_page()
                continue

        browser.close()

    return results


def get_download_link(page_url: str) -> Optional[str]:
    """Resolve the final download URL from a Z-Library book page."""
    if not HAS_PLAYWRIGHT:
        raise RuntimeError("playwright not installed")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(page_url, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(2000)

        dl_btn = page.query_selector("a[href*='download'], .btn-download, [class*='download']")
        if dl_btn:
            href = dl_btn.get_attribute("href")
            browser.close()
            return href
        browser.close()
        return None
