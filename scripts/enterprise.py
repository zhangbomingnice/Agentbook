#!/usr/bin/env python3
"""
Bookbot Enterprise Entry Point

Usage:
    python scripts/enterprise.py                    # Start enterprise agent
    python scripts/enterprise.py --test-search "C++ Primer"  # Test search
    python scripts/enterprise.py --test-llm         # Test LLM connection
"""

import argparse
import json
import logging
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bookbot.enterprise.service import EnterpriseAgent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("bookbot.enterprise.cli")


def test_search(agent: EnterpriseAgent, query: str):
    """Test search pipeline."""
    print(f"\n🔍 Testing search: {query}\n")
    result = agent.searcher.search(query)

    print(f"Search time: {result['search_time_ms']}ms")
    print(f"Keywords: {result['keywords']}")
    print(f"Intent: {json.dumps(result['intent'], ensure_ascii=False)}")
    print(f"\nTop results:")
    for i, book in enumerate(result['top5'], 1):
        print(f"  {i}. {book.title} ({book.source}) - ISBN: {book.isbn}")

    if result['best']:
        print(f"\n✅ Best match: {result['best'].title}")


def test_llm():
    """Test LLM connection."""
    from bookbot.enterprise.llm_client import LLMClient
    llm = LLMClient()

    print("Testing LLM connection...")
    messages = [{"role": "user", "content": "Hello, are you working?"}]
    resp = llm.chat(messages, max_tokens=50)
    print(f"Response: {resp}")


def main():
    parser = argparse.ArgumentParser(description="Bookbot Enterprise")
    parser.add_argument("--test-search", metavar="QUERY", help="Test search")
    parser.add_argument("--test-llm", action="store_true", help="Test LLM")
    args = parser.parse_args()

    if args.test_llm:
        test_llm()
        return

    agent = EnterpriseAgent()

    if args.test_search:
        test_search(agent, args.test_search)
    else:
        # Start main service
        from bookbot.enterprise.service import start_server
        start_server()
        logger.info("Enterprise agent running. Press Ctrl+C to stop.")
        try:
            while True:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            agent.shutdown()
            logger.info("Stopped.")


if __name__ == "__main__":
    main()
