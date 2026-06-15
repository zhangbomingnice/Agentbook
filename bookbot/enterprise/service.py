"""
Enterprise Bookbot Service - 企业级主服务

Features:
- 并发处理: ThreadPoolExecutor (max 20 workers)
- 限流: 每分钟 60 请求
- 健康检查: /health
- 监控: /metrics
- Graceful shutdown
"""

import json
import logging
import signal
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread

from bookbot.enterprise.llm_client import LLMClient
from bookbot.enterprise.search import EnterpriseSearcher
from bookbot.enterprise.memory import SessionMemory
from bookbot.enterprise.downloader import PDFDownloader

logger = logging.getLogger("bookbot.enterprise")


class RateLimiter:
    """Simple rate limiter."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window = window_seconds
        self.requests = []  # list of timestamps

    def is_allowed(self) -> bool:
        now = time.time()
        # Remove expired requests
        self.requests = [t for t in self.requests if now - t < self.window]
        if len(self.requests) < self.max_requests:
            self.requests.append(now)
            return True
        return False


class EnterpriseAgent:
    """Enterprise-grade Bookbot Agent."""

    def __init__(self):
        self.searcher = EnterpriseSearcher()
        self.memory = SessionMemory()
        self.downloader = PDFDownloader()
        self.llm = LLMClient()
        self.rate_limiter = RateLimiter(max_requests=60, window_seconds=60)
        self.executor = ThreadPoolExecutor(max_workers=20)
        self.running = True

    def process_message(self, user_id: str, message: str) -> dict:
        """
        Process a user message.

        Pipeline:
          1. Rate limiting
          2. Add to memory
          3. Intent parsing (LLM)
          4. Search (concurrent)
          5. Judge best match (LLM)
          6. Return response
        """
        # Step 1: Rate limiting
        if not self.rate_limiter.is_allowed():
            return {
                "reply": "请求太频繁，请稍后再试。",
                "error": "rate_limited"
            }

        # Step 2: Add to memory
        self.memory.add_message(user_id, "user", message)

        # Step 3-5: Search
        result = self.searcher.search(message, user_id)

        # Step 6: Build response
        best = result.get("best")
        top5 = result.get("top5", [])

        if not best:
            reply = "抱歉，没有找到您要的书。请检查书名或ISBN是否正确。"
        else:
            reply = self._format_response(best, result)

        # Save assistant response
        self.memory.add_message(user_id, "assistant", reply)

        return {
            "reply": reply,
            "best": best,
            "top5": top5,
            "search_time_ms": result.get("search_time_ms", 0),
        }

    def _format_response(self, best, result: dict) -> str:
        """Format best match into user-friendly response."""
        lines = [f"找到书籍：《{best.title}》"]
        if best.authors:
            lines.append(f"作者：{', '.join(best.authors)}")
        if best.year:
            lines.append(f"出版年份：{best.year}")
        if best.pages:
            lines.append(f"页数：{best.pages}页")
        lines.append(f"来源：{best.source}")

        if best.download_url:
            lines.append(f"\nPDF下载链接：{best.download_url}")

        return "\n".join(lines)

    def shutdown(self):
        """Graceful shutdown."""
        logger.info("Shutting down enterprise agent...")
        self.running = False
        self.executor.shutdown(wait=True)
        self.memory.cleanup_expired()


class HealthHandler(BaseHTTPRequestHandler):
    """HTTP health check handler."""

    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok"}).encode())
        elif self.path == "/metrics":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"requests": len(agent.rate_limiter.requests)}).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # Suppress logs


# Global agent instance
agent = EnterpriseAgent()


def start_server(port: int = 8080):
    """Start HTTP server for health checks."""
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info(f"Health server started on port {port}")
    return server


def main():
    """Main entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    # Start health server
    server = start_server()

    # Handle shutdown signals
    def shutdown_handler(signum, frame):
        logger.info("Received shutdown signal")
        agent.shutdown()
        server.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)

    logger.info("Enterprise Bookbot Agent started")

    # Keep running
    while agent.running:
        time.sleep(1)


if __name__ == "__main__":
    main()
