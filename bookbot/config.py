"""Bookbot configuration."""

import os
from pathlib import Path

# Project root
BASE_DIR = Path(__file__).resolve().parent.parent

# === Memory ===
MEMORY_DB_PATH = os.getenv("BOOKBOT_MEMORY_DB", str(BASE_DIR / "data" / "memory.db"))

# === Search ===
GOOGLE_BOOKS_API_KEY = os.getenv("GOOGLE_BOOKS_API_KEY", "")
OPEN_LIBRARY_ENABLED = True
INTERNET_ARCHIVE_ENABLED = True
ZLIBRARY_ENABLED = True

# Z-Library scraping (mirrors rotate; update when down)
ZLIBRARY_MIRRORS = [
    "https://zlibrary.to",
    "https://1lib.dev",
    "https://libgen.is",  # fallback to libgen
]

# === Pricing ===
DEFAULT_PRICE = 9.9  # 默认定价 ¥9.9 (心理定价)
MIN_PRICE = 3.0
MAX_PRICE = 29.9
TEXTBOOK_PREMIUM = 1.5  # 教材类溢价系数
RARE_BOOK_PREMIUM = 2.0  # 绝版/稀缺溢价系数

# === Xianyu ===
XIANYU_COOKIE = os.getenv("XIANYU_COOKIE", "")
XIANYU_POLL_INTERVAL = int(os.getenv("XIANYU_POLL_INTERVAL", "30"))  # seconds
XIANYU_AUTO_REPLY = os.getenv("BOOKBOT_AUTO_REPLY", "false").lower() == "true"

# === Agent ===
MAX_RETRIES = 2  # search retry count per book
SEARCH_TIMEOUT = 15  # seconds per search provider
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# === Download ===
DOWNLOAD_DIR = Path(os.getenv("BOOKBOT_DOWNLOAD_DIR", str(BASE_DIR / "data" / "downloads")))
MAX_FILE_SIZE_MB = 50  # reject files > 50MB

# === Sales Pipeline ===
SALES_SESSION_DB = os.getenv("BOOKBOT_SESSION_DB", str(BASE_DIR / "data" / "sales_sessions.db"))
XIANYU_COOKIE_FILE = os.getenv("XIANYU_COOKIE_FILE", str(BASE_DIR / "xianyu_cookies.json"))
MAX_CONCURRENT_BUYERS = int(os.getenv("MAX_CONCURRENT_BUYERS", "30"))
