#!/usr/bin/env python3
"""
Bookbot 销售守护进程 - 支持 30 买家并发。

架构：
  主线程: 闲鱼轮询 + 发送回复（Playwright 单线程）
  线程池(30): SalesAgent 处理逻辑

Usage:
    python scripts/sales_daemon.py                  # 启动守护进程
    python scripts/sales_daemon.py --test "C++ Primer"  # 本地测试对话
    python scripts/sales_daemon.py --workers 30     # 指定并发数
"""

import argparse
import logging
import os
import signal
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from queue import Queue, Empty
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv()

from bookbot.pipeline.sales_agent import SalesAgent
from bookbot.xianyu.messenger import XianyuMessenger
from bookbot.config import (
    XIANYU_COOKIE, XIANYU_POLL_INTERVAL,
    SALES_SESSION_DB, XIANYU_COOKIE_FILE, MAX_CONCURRENT_BUYERS,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bookbot.daemon")


@dataclass
class ReplyTask:
    buyer_id: str
    buyer_name: str
    reply: str
    image_url: Optional[str] = None
    file_path: Optional[str] = None


class SalesDaemon:
    """销售守护进程 - Agent 并发 + Playwright 单线程发送."""

    def __init__(self, max_workers: int = 30):
        self.agent = SalesAgent(session_db=SALES_SESSION_DB)
        self.messenger = XianyuMessenger(
            cookie_file=XIANYU_COOKIE_FILE,
            cookie_json=XIANYU_COOKIE,
            headless=True,
            poll_interval=XIANYU_POLL_INTERVAL,
        )
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.reply_queue: Queue[ReplyTask] = Queue()
        self._running = False
        self._processing: set[str] = set()
        self._lock = threading.Lock()

    def _process_message(self, buyer_id: str, buyer_name: str,
                         message: str, is_new_chat: bool):
        """在线程池中处理 Agent 逻辑，结果放入发送队列."""
        try:
            if is_new_chat:
                result = self.agent.handle_new_chat(buyer_id)
                if result["reply"]:
                    self.reply_queue.put(ReplyTask(
                        buyer_id, buyer_name, result["reply"],
                        result.get("image_url"), result.get("file_path"),
                    ))

            if message:
                result = self.agent.handle_message(buyer_id, message)
                if result["reply"] or result.get("file_path"):
                    self.reply_queue.put(ReplyTask(
                        buyer_id, buyer_name, result["reply"],
                        result.get("image_url"), result.get("file_path"),
                    ))
                logger.info(f"[{buyer_name}] state={result['state']}")
        except Exception as e:
            logger.error(f"[{buyer_name}] process error: {e}")
            self.reply_queue.put(ReplyTask(
                buyer_id, buyer_name, "抱歉，处理时出了点问题，请稍后再试或重新描述。"
            ))
        finally:
            with self._lock:
                self._processing.discard(buyer_id)

    def _dispatch_replies(self):
        """主线程发送队列中的回复."""
        while True:
            try:
                task = self.reply_queue.get_nowait()
            except Empty:
                break

            if task.reply:
                self.messenger.send_text(task.buyer_name, task.reply)
            if task.image_url:
                self.messenger.send_image(task.buyer_name, task.image_url)
            if task.file_path:
                self.messenger.send_file(task.buyer_name, task.file_path)

    def _poll_once(self):
        msgs = self.messenger.poll_messages()
        for msg in msgs:
            bid = msg["buyer_id"]
            with self._lock:
                if bid in self._processing:
                    continue
                self._processing.add(bid)

            self.executor.submit(
                self._process_message,
                bid, msg["buyer_name"], msg["message"], msg["is_new_chat"],
            )

    def start(self):
        if not self.messenger.start():
            logger.error("Failed to start Xianyu messenger. Check cookies.")
            sys.exit(1)

        self._running = True
        logger.info(f"Sales daemon started (workers={self.executor._max_workers})")

        last_cleanup = time.time()
        try:
            while self._running:
                self._poll_once()
                self._dispatch_replies()

                if time.time() - last_cleanup > 3600:
                    self.agent.cleanup()
                    last_cleanup = time.time()

                time.sleep(self.messenger.poll_interval)
        except KeyboardInterrupt:
            self.shutdown()

    def shutdown(self):
        logger.info("Shutting down...")
        self._running = False
        self.executor.shutdown(wait=True)
        self._dispatch_replies()
        self.agent.cleanup()
        self.messenger.close()


def test_conversation(query: str, buyer_id: str = "test_user"):
    """本地测试对话流程（不需要闲鱼）."""
    agent = SalesAgent(session_db="/tmp/bookbot_test_session.db")

    print("=== 新会话问候 ===")
    r = agent.handle_new_chat(buyer_id)
    print(r["reply"])

    print(f"\n=== 买家: {query} ===")
    r = agent.handle_message(buyer_id, query)
    print(r["reply"])
    if r.get("image_url"):
        print(f"[封面] {r['image_url']}")
    print(f"[状态] {r['state']}")

    print("\n=== 买家: 是 ===")
    r = agent.handle_message(buyer_id, "是")
    print(r["reply"])
    if r.get("file_path"):
        print(f"[PDF] {r['file_path']}")
    print(f"[状态] {r['state']}")


def main():
    parser = argparse.ArgumentParser(description="Bookbot Sales Daemon")
    parser.add_argument("--test", metavar="QUERY", help="本地测试对话")
    parser.add_argument("--workers", type=int, default=MAX_CONCURRENT_BUYERS)
    parser.add_argument("--buyer-id", default="test_user")
    args = parser.parse_args()

    if args.test:
        test_conversation(args.test, args.buyer_id)
        return

    daemon = SalesDaemon(max_workers=args.workers)

    def shutdown_handler(sig, frame):
        daemon.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)
    daemon.start()


if __name__ == "__main__":
    main()
