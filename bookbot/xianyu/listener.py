#!/usr/bin/env python3
"""
Xianyu (闲鱼) listener - monitors messages and triggers the agent.

Two modes:
  1. WebSocket mode: connects to Xianyu's internal API via cookies
  2. Polling mode: periodically checks messages via browser automation

For production, use a persistent Xianyu session with cookies.
"""

import json
import logging
import time
import threading
from typing import Callable, Optional

logger = logging.getLogger("bookbot.xianyu")


class XianyuListener:
    """Base listener interface."""

    def __init__(self, cookie: str, on_message: Callable):
        self.cookie = cookie
        self.on_message = on_message
        self._running = False

    def start(self):
        raise NotImplementedError

    def stop(self):
        self._running = False


class PollingXianyuListener(XianyuListener):
    """Poll-based xianyu message checker using Playwright browser automation."""

    def __init__(self, cookie: str, on_message: Callable,
                 poll_interval: int = 30,
                 headless: bool = True):
        super().__init__(cookie, on_message)
        self.poll_interval = poll_interval
        self.headless = headless
        self._last_msg_id = None
        self._browser = None
        self._page = None

    def start(self):
        self._running = True
        logger.info("Starting Xianyu polling listener (interval=%ds)", self.poll_interval)
        threading.Thread(target=self._poll_loop, daemon=True).start()

    def _poll_loop(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.error("playwright not installed. Run: pip install playwright && playwright install chromium")
            return

        with sync_playwright() as p:
            self._browser = p.chromium.launch(headless=self.headless)
            context = self._browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 800},
            )
            # Load cookies
            if self.cookie:
                self._load_cookies(context)

            self._page = context.new_page()
            self._page.goto("https://www.goofish.com/message", wait_until="networkidle", timeout=30000)
            logger.info("Logged into Xianyu (Goofish)")

            while self._running:
                try:
                    self._check_messages()
                    time.sleep(self.poll_interval)
                except Exception as e:
                    logger.warning(f"Poll error: {e}")
                    time.sleep(self.poll_interval * 2)

            self._browser.close()

    def _check_messages(self):
        """Check for new messages."""
        self._page.reload(wait_until="networkidle", timeout=30000)

        # Wait for message list
        self._page.wait_for_timeout(3000)

        # Extract conversation list
        # Selectors may change with Xianyu updates
        conv_items = self._page.query_selector_all(
            '[class*="conversation"], [class*="chat-item"], [data-testid*="message"]'
        )

        for item in conv_items:
            try:
                name_el = item.query_selector('[class*="name"], [class*="title"], .user-name')
                name = name_el.inner_text() if name_el else "unknown"

                preview_el = item.query_selector('[class*="preview"], [class*="content"], .last-msg')
                preview = preview_el.inner_text() if preview_el else ""

                if preview:
                    data = {
                        "buyer_name": name,
                        "message": preview,
                        "timestamp": time.time(),
                    }
                    self.on_message(json.dumps(data, ensure_ascii=False))
            except Exception:
                continue

    def _load_cookies(self, context):
        """Load cookies from the cookie string (JSON array format)."""
        try:
            cookies = json.loads(self.cookie)
            context.add_cookies(cookies)
        except json.JSONDecodeError:
            # Try as key=value format
            logger.warning("Could not parse cookie as JSON, using empty context")
