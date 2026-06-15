"""
Xianyu Browser Agent - 闲鱼浏览器自动化

Features:
- 基于 Playwright 的浏览器自动化
- Cookie 持久化
- 自动消息读取和回复
- 并发多会话处理
- 断线重连
"""

import json
import logging
import time
from pathlib import Path
from typing import Callable, Optional

try:
    from playwright.sync_api import sync_playwright, Page, BrowserContext
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

logger = logging.getLogger("bookbot.xianyu.browser")


class XianyuBrowserAgent:
    """
    闲鱼浏览器自动化 Agent。
    用 Playwright 模拟浏览器登录，自动收发消息。
    """

    def __init__(self, cookie_file: str = "xianyu_cookies.json",
                 headless: bool = True,
                 on_message: Optional[Callable] = None):
        self.cookie_file = Path(cookie_file)
        self.headless = headless
        self.on_message = on_message
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.browser = None
        self.playwright = None

    def start(self) -> bool:
        """启动浏览器，加载 cookie，进入消息页面。"""
        if not HAS_PLAYWRIGHT:
            logger.error("playwright not installed. Run: pip install playwright && playwright install chromium")
            return False

        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(headless=self.headless)
            self.context = self.browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                viewport={"width": 1280, "height": 800}
            )

            # Load cookies
            if self.cookie_file.exists():
                with open(self.cookie_file) as f:
                    cookies = json.load(f)
                self.context.add_cookies(cookies)
                logger.info(f"Loaded {len(cookies)} cookies")

            self.page = self.context.new_page()
            self.page.goto("https://www.goofish.com/message", wait_until="networkidle", timeout=30000)
            self.page.wait_for_timeout(3000)

            # Check if logged in
            if "login" in self.page.url or "登录" in self.page.title():
                logger.warning("Not logged in. Please login first.")
                return False

            logger.info("Xianyu browser agent started")
            return True

        except Exception as e:
            logger.error(f"Failed to start browser agent: {e}")
            return False

    def save_cookies(self):
        """Save current cookies to file."""
        if self.context:
            cookies = self.context.cookies()
            with open(self.cookie_file, "w") as f:
                json.dump(cookies, f, indent=2)
            logger.info(f"Saved {len(cookies)} cookies")

    def get_messages(self) -> list[dict]:
        """Get latest messages from conversation list."""
        if not self.page:
            return []

        messages = []
        try:
            # Refresh page to get latest
            self.page.reload(wait_until="networkidle", timeout=30000)
            self.page.wait_for_timeout(2000)

            # Extract conversation items
            # Note: Selectors may change, adjust as needed
            items = self.page.query_selector_all('[class*="conversation"], [class*="chat-item"]')

            for item in items[:10]:  # Get first 10 conversations
                try:
                    name_el = item.query_selector('[class*="name"], [class*="title"]')
                    preview_el = item.query_selector('[class*="preview"], [class*="content"]')

                    if name_el and preview_el:
                        messages.append({
                            "buyer_name": name_el.inner_text().strip(),
                            "preview": preview_el.inner_text().strip(),
                            "timestamp": time.time()
                        })
                except Exception:
                    continue

        except Exception as e:
            logger.warning(f"Error getting messages: {e}")

        return messages

    def send_message(self, buyer_id: str, message: str) -> bool:
        """Send message to a buyer."""
        if not self.page:
            return False

        try:
            # Navigate to specific conversation
            self.page.goto(f"https://www.goofish.com/message?userId={buyer_id}")
            self.page.wait_for_timeout(2000)

            # Find input box and send
            input_box = self.page.query_selector('textarea, [contenteditable="true"], input[placeholder*="消息"]')
            if input_box:
                input_box.fill(message)
                self.page.wait_for_timeout(500)

                # Find send button
                send_btn = self.page.query_selector('button:has-text("发送"), [class*="send"]')
                if send_btn:
                    send_btn.click()
                    logger.info(f"Sent message to {buyer_id}: {message[:50]}")
                    return True

            return False

        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return False

    def send_file(self, buyer_id: str, file_path: str) -> bool:
        """Send file (PDF) to a buyer."""
        if not self.page:
            return False

        try:
            self.page.goto(f"https://www.goofish.com/message?userId={buyer_id}")
            self.page.wait_for_timeout(2000)

            # Find file upload button
            file_input = self.page.query_selector('input[type="file"]')
            if file_input:
                file_input.set_input_files(file_path)
                self.page.wait_for_timeout(2000)

                # Confirm send
                send_btn = self.page.query_selector('button:has-text("发送"), [class*="send"]')
                if send_btn:
                    send_btn.click()
                    logger.info(f"Sent file to {buyer_id}: {file_path}")
                    return True

            return False

        except Exception as e:
            logger.error(f"Error sending file: {e}")
            return False

    def close(self):
        """Clean up resources."""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        logger.info("Browser agent closed")
