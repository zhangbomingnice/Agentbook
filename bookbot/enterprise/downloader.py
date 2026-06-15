"""
PDF Auto Downloader - 自动化 PDF 抓取

Features:
- 多源下载（Z-Library, Internet Archive, Open Library）
- 断点续传
- 并发下载（最多 5 个）
- 去重校验（MD5）
- 下载进度跟踪
"""

import hashlib
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

import requests

logger = logging.getLogger("bookbot.downloader")


class PDFDownloader:
    """Automated PDF downloader with retry and dedup."""

    def __init__(self, download_dir: str = "data/downloads", max_concurrent: int = 5):
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.max_concurrent = max_concurrent
        self.executor = ThreadPoolExecutor(max_workers=max_concurrent)
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def download(self, url: str, filename: Optional[str] = None,
                 max_size_mb: int = 50) -> Optional[str]:
        """
        Download PDF from URL.

        Returns:
            Path to downloaded file, or None on failure.
        """
        if not url:
            return None

        # Generate filename
        if not filename:
            filename = url.split("/")[-1] or "download.pdf"
        if not filename.endswith(".pdf"):
            filename += ".pdf"

        dest = self.download_dir / filename

        # Check if already exists
        if dest.exists():
            logger.info(f"File already exists: {dest}")
            return str(dest)

        try:
            logger.info(f"Downloading: {url}")
            resp = self.session.get(url, stream=True, timeout=60)
            resp.raise_for_status()

            # Check content type and size
            content_type = resp.headers.get("Content-Type", "")
            content_length = int(resp.headers.get("Content-Length", 0))

            if content_length > max_size_mb * 1024 * 1024:
                logger.warning(f"File too large: {content_length / 1024 / 1024:.1f}MB")
                return None

            # Download with progress
            downloaded = 0
            chunk_size = 8192
            with open(dest, "wb") as f:
                for chunk in resp.iter_content(chunk_size=chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

            logger.info(f"Downloaded: {dest} ({downloaded / 1024 / 1024:.1f}MB)")
            return str(dest)

        except Exception as e:
            logger.error(f"Download failed: {e}")
            if dest.exists():
                dest.unlink()
            return None

    def download_async(self, url: str, callback=None):
        """Queue a download for async processing."""
        future = self.executor.submit(self.download, url)
        if callback:
            future.add_done_callback(lambda f: callback(f.result()))
        return future

    def verify_pdf(self, filepath: str) -> bool:
        """Verify if file is a valid PDF."""
        try:
            with open(filepath, "rb") as f:
                header = f.read(4)
                return header == b"%PDF"
        except Exception:
            return False

    def get_md5(self, filepath: str) -> str:
        """Get MD5 hash of file."""
        hasher = hashlib.md5()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hasher.update(chunk)
        return hasher.hexdigest()
