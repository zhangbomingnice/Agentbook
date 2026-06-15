"""
Bookbot Agent - Core orchestrator.

Design principles:
- Stateless search (no LLM needed) for speed + low token cost
- Memory-driven buyer adaptation (repeat buyers get discounts)
- Deterministic pipeline: receive → parse → search → price → deliver
- Each step has fixed prompt templates, minimal LLM usage
"""

import logging
from typing import Optional

from bookbot.agent.memory import AgentMemory
from bookbot.searchers import BookSearcher, BookResult
from bookbot.pricing.engine import PricingEngine, BookCategory
from bookbot.config import LOG_LEVEL

logger = logging.getLogger("bookbot.agent")
logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))


class BookbotAgent:
    """Main agent that processes book requests end-to-end."""

    def __init__(self, memory_db: str = None):
        self.memory = AgentMemory(memory_db)
        self.searcher = BookSearcher()
        self.pricer = PricingEngine()

    # ── Message Interpretation ──
    def interpret(self, message: str, buyer_id: str) -> dict:
        """
        Parse a buyer message into structured intent.
        Pure regex/string parsing - no LLM, zero token cost.
        """
        msg = message.strip()
        intent = {
            "type": "unknown",
            "query": "",
            "isbn": "",
            "raw": msg,
        }

        # ISBN detection
        from bookbot.utils.helpers import extract_isbn
        isbn = extract_isbn(msg)
        if isbn:
            intent["isbn"] = isbn
            intent["type"] = "isbn_lookup"
            intent["query"] = msg.replace(isbn, "").strip(" -()[]【】")
            return intent

        # Explicit search patterns
        search_triggers = ["有没有", "求", "找", "买", "pdf", "PDF", "搜", "想要", "需要", "要"]
        for trigger in search_triggers:
            if trigger in msg:
                intent["type"] = "search"
                # Remove casual language noise
                query = msg
                for noise in ["有没有", "求", "找一下", "帮我", "麻烦", "请问", "有没有", "这本书", "那本"]:
                    query = query.replace(noise, " ")
                intent["query"] = query.strip()
                return intent

        # Greeting / small talk
        greetings = ["你好", "在吗", "在不在", "hi", "hello", "嗨"]
        for g in greetings:
            if msg.lower().startswith(g) or msg.lower() == g:
                intent["type"] = "greeting"
                return intent

        # Price inquiry
        if "价格" in msg or "多少钱" in msg or "怎么收费" in msg:
            intent["type"] = "price_inquiry"
            return intent

        # Default: treat as a book title
        if len(msg) <= 80:
            intent["type"] = "search"
            intent["query"] = msg

        return intent

    # ── Request Processing ──
    def process(self, message: str, buyer_id: str) -> dict:
        """
        Main entry point: process a buyer message.
        Returns a response dict with reply text and any actions.
        """
        # 1. Record buyer
        profile = self.memory.record_buyer(buyer_id, message)

        # 2. Interpret intent
        intent = self.interpret(message, buyer_id)
        logger.info(f"[{buyer_id}] intent={intent['type']} query='{intent.get('query', '')}'")

        # 3. Route
        if intent["type"] == "greeting":
            is_old = profile.query_count > 1
            reply = (
                f"你好！我是书店机器人，帮你找PDF电子书。"
                f"直接发书名+作者（或ISBN）给我就行。" if not is_old
                else f"欢迎回来！已经帮你找过{profile.query_count}本书了，有什么需要直接说～"
            )
            return {"reply": reply, "intent": intent}

        elif intent["type"] == "price_inquiry":
            reply = (
                "定价根据书籍类型有所不同：\n"
                "• 教材/教辅：¥12.9\n"
                "• 技术/编程：¥14.9\n"
                "• 学术专著：¥15.9\n"
                "• 经管商业：¥10.9\n"
                "• 小说文学：¥6.9\n"
                "• 绝版稀缺：¥25.9\n\n"
                "老客户自动打8折 📚 书找到后按实际定价收费"
            )
            return {"reply": reply, "intent": intent}

        elif intent["type"] in ("search", "isbn_lookup"):
            # Check if we searched this before and got nothing
            if self.memory.failed_searches(buyer_id, intent["query"]):
                self.memory.record_search(buyer_id, intent["query"], 0)
                reply = (
                    f"抱歉，之前搜过「{intent['query']}」没有找到可用的PDF版本。\n"
                    "建议：\n"
                    "1. 检查一下书名/作者拼写\n"
                    "2. 试试英文原名（外文书效果更好）\n"
                    "3. 提供ISBN编号\n"
                    "4. 这本书可能确实没有公开电子版"
                )
                return {"reply": reply, "intent": intent}

            # Search
            best, all_results, path = self.searcher.find(intent["query"], buyer_id)
            self.memory.record_search(buyer_id, intent["query"], len(all_results))

            if not best:
                reply = (
                    f"搜了一圈没找到「{intent['query']}」的PDF版本。\n"
                    "再试试？可以发ISBN给我，或者用英文书名搜索效果更好。"
                )
                return {"reply": reply, "intent": intent, "results": all_results}

            # Price it
            price_info = self.pricer.price(
                best.title, best.authors, best.isbn, best.pages, buyer_id, self.memory
            )

            # Build reply
            reply = self._build_book_reply(best, price_info, buyer_id, profile)

            logger.info(f"[{buyer_id}] FOUND: {best.title} from {best.source} ¥{price_info.final_price:.1f}")

            return {
                "reply": reply,
                "intent": intent,
                "book": best,
                "price": price_info,
                "results": all_results,
            }

        else:
            reply = "能告诉我你想找什么书吗？发书名+作者（或ISBN）最快～"
            return {"reply": reply, "intent": intent}

    def _build_book_reply(self, book: BookResult, price, buyer_id: str, profile) -> str:
        """Build a natural Chinese reply for the found book."""

        lines = [f"找到了：《{book.title}》"]

        if book.authors:
            lines.append(f"作者：{', '.join(book.authors)}")
        if book.year:
            lines.append(f"年份：{book.year}")
        if book.pages:
            lines.append(f"页数：{book.pages}页")

        lines.append(f"\n价格：¥{price.final_price:.1f}")

        if price.category != BookCategory.GENERAL:
            lines[-1] += f"（{price.category.value}类）"

        # Loyalty note
        if profile.query_count >= 3:
            lines.append("老客户8折优惠已生效")

        # Delivery
        if book.download_url:
            lines.append(f"\n已可交付，确认购买后立即发送📖")
        elif book.pdf_url:
            lines.append(f"\n已找到资源，确认后发送📖")
        else:
            lines.append(f"\n需要确认一下，稍后同步📖")

        # Multi-result note
        lines.append(f"\n如果这不是你要的书，我可以继续帮你找～")

        return "\n".join(lines)

    def confirm_purchase(self, buyer_id: str, isbn: str, title: str, price: float) -> dict:
        """Handle purchase confirmation."""
        self.memory.add_purchase(buyer_id, isbn, title, price)
        self.memory.record_transaction(buyer_id, isbn, title, price, "completed")
        return {
            "reply": f"订单确认 ✓\n《{title}》¥{price:.1f}\n正在发送中，请稍候...",
            "action": "deliver",
        }

    def close(self):
        """Clean up resources."""
        self.memory.close()
