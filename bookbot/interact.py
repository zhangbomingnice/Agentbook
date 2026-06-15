#!/usr/bin/env python3
"""Interactive CLI for testing the Bookbot agent."""

import argparse
import logging
import sys

from bookbot.agent import BookbotAgent
from bookbot.config import MEMORY_DB_PATH

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("bookbot.interact")


def print_reply(result: dict):
    print(f"\n{'─' * 50}")
    print(f">>> {result['reply']}")
    if "price" in result:
        p = result["price"]
        print(f"    [定价详情: {p.reasoning}]")
    if "book" in result and result["book"]:
        b = result["book"]
        print(f"    [来源: {b.source}]")
        if b.pdf_url:
            print(f"    [PDF: {b.pdf_url}]")
    print(f"{'─' * 50}\n")


def interactive_mode(agent: BookbotAgent, buyer_id: str = "cli_user"):
    """Run an interactive REPL."""
    print("=" * 50)
    print("  📚 Bookbot Agent - 测试模式")
    print("  输入书名/ISBN 搜索， Ctrl+C 退出")
    print("=" * 50)

    while True:
        try:
            msg = input(f"[{buyer_id}] > ").strip()
            if not msg:
                continue
            if msg in ("quit", "exit", "q"):
                print("再见！")
                break

            result = agent.process(msg, buyer_id)
            print_reply(result)

        except KeyboardInterrupt:
            print("\n\n再见！")
            break
        except Exception as e:
            print(f"[ERROR] {e}")


def main():
    parser = argparse.ArgumentParser(description="Bookbot agent CLI")
    parser.add_argument("--message", "-m", help="Process single message and exit")
    parser.add_argument("--buyer-id", default="cli_user", help="Buyer ID for memory")
    parser.add_argument("--memory", default=None, help="Path to memory database")
    args = parser.parse_args()

    agent = BookbotAgent(memory_db=args.memory or MEMORY_DB_PATH)

    try:
        if args.message:
            result = agent.process(args.message, args.buyer_id)
            print_reply(result)
        else:
            interactive_mode(agent, args.buyer_id)
    finally:
        agent.close()


if __name__ == "__main__":
    main()
