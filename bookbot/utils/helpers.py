"""Utility helpers."""

import re
import unicodedata


def normalize_query(text: str) -> str:
    """Normalize book title/author query for consistent searching.
    Preserves CJK characters,ASCII-letters, digits. Strips punctuation."""
    # NFKD normalize then remove combining marks
    t = unicodedata.normalize("NFKD", text)
    # Keep: ASCII alnum, CJK unicode ranges, spaces
    import re
    t = re.sub(r'[^\w\s一-鿿㐀-䶿]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t.lower()


def extract_isbn(text: str) -> str:
    """Extract ISBN-10 or ISBN-13 from arbitrary text."""
    # Remove common noise
    clean = re.sub(r'[-\s]', '', text)

    # ISBN-13: 13 digits
    m13 = re.search(r'97[89]\d{10}', clean)
    if m13:
        return m13.group()

    # ISBN-10: 10 digits/X
    m10 = re.search(r'\d{9}[\dXx]', clean)
    if m10:
        return m10.group().upper()

    return ""


def truncate(text: str, max_len: int = 100) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


def format_price(price: float) -> str:
    """Format price with Chinese RMB symbol."""
    return f"¥{price:.1f}"
