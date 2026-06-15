"""
闲鱼消息收发器 - 支持并发买家、自动问候、回复、发图、发PDF。

用 Playwright 操作 goofish.com 消息页面。
"""

import json
import logging
import threading
import time
from pathlib import Path
from typing import Callable, Optional

try:
    from playwright.sync_api import sync_playwright, Page, BrowserContext
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

logger = logging.getLogger("bookbot.xianyu.messenger")

GOOFISH_MSG_URL = "https://www.goofish.com/im"


class XianyuMessenger:
    """
    闲鱼消息收发器。
    - 轮询新消息
    - 打开对话发送文字/图片/文件
    - 线程安全（send 加锁）
    """

    def __init__(self, cookie_file: str = "xianyu_cookies.json",
                 cookie_json: str = "",
                 headless: bool = True,
                 poll_interval: int = 5):
        self.cookie_file = Path(cookie_file)
        self.cookie_json = cookie_json
        self.headless = headless
        self.poll_interval = poll_interval
        self._send_lock = threading.Lock()
        self._seen_msgs: dict[str, str] = {}   # buyer_id -> last_msg_hash
        self._greeted: set[str] = set()
        self._running = False
        self._page: Optional[Page] = None
        self._context: Optional[BrowserContext] = None
        self._browser = None
        self._playwright = None

    def start(self) -> bool:
        if not HAS_PLAYWRIGHT:
            logger.error("playwright not installed")
            return False
        try:
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(headless=self.headless)
            self._context = self._browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 800},
            )
            self._load_cookies()
            self._page = self._context.new_page()
            self._page.goto(GOOFISH_MSG_URL, wait_until="domcontentloaded", timeout=60000)
            self._page.wait_for_timeout(3000)
            self._running = True
            logger.info("XianyuMessenger started")
            return True
        except Exception as e:
            logger.error(f"Messenger start failed: {e}")
            return False

    def _load_cookies(self):
        cookies = []
        if self.cookie_json:
            try:
                cookies = json.loads(self.cookie_json)
            except json.JSONDecodeError:
                pass
        elif self.cookie_file.exists():
            with open(self.cookie_file) as f:
                cookies = json.load(f)
        if cookies:
            self._context.add_cookies(cookies)
            logger.info(f"Loaded {len(cookies)} cookies")

    def poll_messages(self) -> list[dict]:
        """轮询新消息，返回 [{buyer_id, buyer_name, message, is_new_chat}]"""
        if not self._page or not self._running:
            return []

        new_msgs = []
        try:
            self._page.reload(wait_until="domcontentloaded", timeout=30000)
            self._page.wait_for_timeout(2000)

            items = self._page.query_selector_all(
                '[class*="conversation"], [class*="session-item"], [class*="chat-item"], li[class*="item"]'
            )

            for item in items[:30]:
                try:
                    name_el = item.query_selector(
                        '[class*="name"], [class*="nick"], [class*="title"], [class*="user"]'
                    )
                    preview_el = item.query_selector(
                        '[class*="preview"], [class*="content"], [class*="last"], [class*="msg"]'
                    )
                    if not name_el:
                        continue

                    name = name_el.inner_text().strip()
                    preview = preview_el.inner_text().strip() if preview_el else ""
                    buyer_id = name  # 用昵称作 ID，后续可改进

                    msg_hash = f"{name}:{preview}"
                    is_new = buyer_id not in self._seen_msgs
                    is_updated = self._seen_msgs.get(buyer_id) != msg_hash

                    if is_new:
                        self._seen_msgs[buyer_id] = msg_hash
                        new_msgs.append({
                            "buyer_id": buyer_id,
                            "buyer_name": name,
                            "message": preview,
                            "is_new_chat": True,
                        })
                    elif is_updated and preview:
                        self._seen_msgs[buyer_id] = msg_hash
                        new_msgs.append({
                            "buyer_id": buyer_id,
                            "buyer_name": name,
                            "message": preview,
                            "is_new_chat": False,
                        })
                except Exception:
                    continue
        except Exception as e:
            logger.warning(f"Poll error: {e}")

        return new_msgs

    def open_conversation(self, buyer_name: str) -> bool:
        """点击打开指定买家的对话."""
        try:
            items = self._page.query_selector_all(
                '[class*="conversation"], [class*="session-item"], [class*="chat-item"]'
            )
            for item in items:
                text = item.inner_text()
                if buyer_name in text:
                    item.click()
                    self._page.wait_for_timeout(1500)
                    return True
            return False
        except Exception as e:
            logger.error(f"Open conversation failed: {e}")
            return False

    def send_text(self, buyer_name: str, text: str) -> bool:
        """发送文字消息."""
        with self._send_lock:
            try:
                if not self.open_conversation(buyer_name):
                    logger.warning(f"Cannot find conversation: {buyer_name}")
                    return False

                input_box = self._page.query_selector(
                    'textarea, [contenteditable="true"], '
                    'div[class*="input"] textarea, div[class*="editor"]'
                )
                if not input_box:
                    input_box = self._page.query_selector('input[placeholder*="输入"], input[placeholder*="消息"]')

                if not input_box:
                    logger.warning("Input box not found")
                    return False

                input_box.click()
                input_box.fill(text)
                self._page.wait_for_timeout(300)

                send_btn = self._page.query_selector(
                    'button:has-text("发送"), [class*="send-btn"], [class*="sendBtn"]'
                )
                if send_btn:
                    send_btn.click()
                    self._page.wait_for_timeout(500)
                    logger.info(f"Sent to {buyer_name}: {text[:50]}...")
                    return True

                # 回车发送
                input_box.press("Enter")
                self._page.wait_for_timeout(500)
                return True
            except Exception as e:
                logger.error(f"Send text failed: {e}")
                return False

    def send_image(self, buyer_name: str, image_url: str) -> bool:
        """发送图片（先下载再上传）."""
        if not image_url:
            return False
        try:
            import requests
            import tempfile
            resp = requests.get(image_url, timeout=10)
            if resp.status_code != 200:
                return False
            ext = ".jpg" if "jpeg" in resp.headers.get("Content-Type", "") else ".png"
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
                f.write(resp.content)
                return self.send_file(buyer_name, f.name)
        except Exception as e:
            logger.warning(f"Send image failed: {e}")
            return False

    def send_file(self, buyer_name: str, file_path: str) -> bool:
        """发送文件（PDF）."""
        with self._send_lock:
            try:
                if not self.open_conversation(buyer_name):
                    return False

                file_input = self._page.query_selector('input[type="file"]')
                if not file_input:
                    # 尝试点击附件按钮
                    attach_btn = self._page.query_selector(
                        '[class*="attach"], [class*="file"], [class*="upload"], button[aria-label*="文件"]'
                    )
                    if attach_btn:
                        attach_btn.click()
                        self._page.wait_for_timeout(500)
                        file_input = self._page.query_selector('input[type="file"]')

                if file_input:
                    file_input.set_input_files(file_path)
                    self._page.wait_for_timeout(2000)
                    send_btn = self._page.query_selector('button:has-text("发送")')
                    if send_btn:
                        send_btn.click()
                    logger.info(f"Sent file to {buyer_name}: {file_path}")
                    return True

                # 无法发文件时，发下载链接
                if file_path.startswith("http"):
                    return self.send_text(buyer_name, f"PDF下载链接：{file_path}")
                return False
            except Exception as e:
                logger.error(f"Send file failed: {e}")
                return False

    def save_cookies(self):
        if self._context and self.cookie_file:
            cookies = self._context.cookies()
            with open(self.cookie_file, "w") as f:
                json.dump(cookies, f, indent=2)

    def close(self):
        self._running = False
        try:
            self.save_cookies()
        except Exception:
            pass
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()
        logger.info("Messenger closed")
