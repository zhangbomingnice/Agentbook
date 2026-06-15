#!/usr/bin/env python3
"""
Agent loop - the main daemon that runs the agent on the server.

Architecture:
  ┌─────────────┐
  │  Xianyu API │  (WebSocket / Poll)
  │  (buyer msgs)│
  └──────┬──────┘
         │ message
         ▼
  ┌─────────────┐     ┌──────────────┐
  │  bookbot.py  │────▶│ Agent Memory │ (SQLite)
  │  (agent)     │     │ (buyer data) │
  └──────┬──────┘     └──────────────┘
         │
    ┌────┴────┬────────┬──────────┐
    ▼         ▼        ▼          ▼
  OL     Google Books  IA    Z-Library
  (search providers)
    │         │        │          │
    └────┬────┴────────┴──────────┘
         │ best match
         ▼
  ┌─────────────┐
  │  Pricing    │ → ¥
  │  Engine     │
  └──────┬──────┘
         │ formatted reply
         ▼
  ┌─────────────┐
  │  Xianyu API │ → send reply
  │  (buyer)    │
  └─────────────┘

Usage:
    python scripts/run_agent.py                    # interactive
    python scripts/run_agent.py --daemon           # server daemon
    python scripts/run_agent.py --test-search "C++ Primer"  # test search only
"""

import argparse
import json
import logging
import os
import signal
import sys
import time

# Ensure project root is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bookbot.agent import BookbotAgent
from bookbot.xianyu.listener import PollingXianyuListener
from bookbot.config import MEMORY_DB_PATH, XIANYU_COOKIE, XIANYU_POLL_INTERVAL

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("bookbot.daemon")


def handle_message(raw_json: str, agent: BookbotAgent):
    """Callback when a new Xianyu message arrives."""
    try:
        data = json.loads(raw_json)
        buyer_id = data.get("buyer_id", data.get("buyer_name", "unknown"))
        message = data.get("message", "")

        if not message:
            return

        logger.info(f"[{buyer_id}] received: {message[:80]}")

        result = agent.process(message, str(buyer_id))

        # In production, this would POST back to Xianyu API
        logger.info(f"[{buyer_id}] reply: {result['reply'][:100]}...")

        # TODO: send reply to xianyu via API
        # xianyu_client.send_message(buyer_id, result["reply"])

        if "action" in result and result["action"] == "deliver":
            logger.info(f"[{buyer_id}] TRIGGER DELIVERY")

    except Exception as e:
        logger.error(f"Error handling message: {e}")


def test_search(query: str):
    """Test the search pipeline without full agent."""
    from bookbot.searchers import BookSearcher
    from bookbot.pricing.engine import PricingEngine

    print(f"\n🔍 Searching: {query}\n")

    searcher = BookSearcher()
    pricer = PricingEngine()

    best, results, path = searcher.find(query)

    print(f"  Search path: {path}")
    print(f"  Total results: {len(results)}")

    if best:
        print(f"\n  ✅ Best match:")
        print(f"     Title: {best.title}")
        print(f"     Authors: {', '.join(best.authors)}")
        print(f"     Source: {best.source}")
        print(f"     ISBN: {best.isbn}")
        print(f"     Pages: {best.pages}")
        print(f"     Confidence: {best.confidence:.2f}")

        price = pricer.price(best.title, best.authors, best.isbn, best.pages)
        print(f"     Price: ¥{price.final_price:.1f}")
        print(f"     Reasoning: {price.reasoning}")

        if best.download_url:
            print(f"     Download: {best.download_url}")
    else:
        print(f"\n  ❌ No results found")

    if len(results) > 1:
        print(f"\n  Other candidates:")
        for r in results[1:]:
            print(f"    - {r.title} ({r.source})")


def main():
    parser = argparse.ArgumentParser(description="Bookbot agent daemon")
    parser.add_argument("--daemon", action="store_true", help="Run as a daemon (listens for Xianyu messages)")
    parser.add_argument("--test-search", metavar="QUERY", help="Test search for a book")
    parser.add_argument("--memory", default=None, help="Path to memory DB")
    args = parser.parse_args()

    agent = BookbotAgent(memory_db=args.memory or MEMORY_DB_PATH)

    if args.test_search:
        test_search(args.test_search)
    elif args.daemon:
        if not XIANYU_COOKIE:
            logger.error("XIANYU_COOKIE not set. Export it or add to .env")
            sys.exit(1)

        logger.info("Starting Bookbot daemon on Xianyu...")
        listener = PollingXianyuListener(
            cookie=XIANYU_COOKIE,
            on_message=lambda m: handle_message(m, agent),
            poll_interval=XIANYU_POLL_INTERVAL,
            headless=True,
        )

        # Graceful shutdown
        def shutdown(sig, frame):
            logger.info("Shutting down...")
            listener.stop()
            agent.close()
            sys.exit(0)

        signal.signal(signal.SIGINT, shutdown)
        signal.signal(signal.SIGTERM, shutdown)

        listener.start()
        logger.info("Daemon running. Press Ctrl+C to stop.")
        while True:
            time.sleep(1)
    else:
        # Interactive
        from bookbot.interact import interactive_mode
        interactive_mode(agent)


if __name__ == "__main__":
    main()
