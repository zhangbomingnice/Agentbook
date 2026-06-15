"""
销售 Agent - 核心状态机，编排 LLM + Python 检索 + 会话管理。

支持 30 买家并发（由外层 ThreadPoolExecutor 保证）。
"""

import logging
from typing import Optional

from bookbot.pipeline.states import ConversationState, CONFIRM_WORDS, DENY_WORDS
from bookbot.pipeline.session import SessionStore, UserSession
from bookbot.pipeline.search_provider import HybridSearchProvider, BookCandidate
from bookbot.pipeline.llm_orchestrator import LLMOrchestrator
from bookbot.pipeline import templates as T
from bookbot.enterprise.downloader import PDFDownloader
from bookbot.config import DOWNLOAD_DIR

logger = logging.getLogger("bookbot.sales_agent")


class SalesAgent:
    """售书对话 Agent - 状态机驱动."""

    def __init__(self, session_db: str = "data/sessions.db",
                 search_provider=None, llm=None):
        self.sessions = SessionStore(session_db)
        self.search = search_provider or HybridSearchProvider()
        self.llm = llm or LLMOrchestrator()
        self.downloader = PDFDownloader(download_dir=str(DOWNLOAD_DIR))

    def handle_message(self, user_id: str, message: str) -> dict:
        """
        处理一条买家消息，返回:
        {
            "reply": str,           # 文字回复
            "image_url": str|None,  # 封面图 URL
            "file_path": str|None,  # 需发送的 PDF 路径
            "state": str,
        }
        """
        session = self.sessions.get(user_id)
        msg = message.strip()

        # 过期重置
        if session.is_expired() and session.state != ConversationState.NEW:
            session.reset()
            self.sessions.save(session)
            return self._respond(session, T.SESSION_EXPIRED)

        session.add_message("user", msg)
        result = self._dispatch(session, msg)
        session.add_message("assistant", result["reply"])
        self.sessions.save(session)
        return result

    def handle_new_chat(self, user_id: str) -> dict:
        """买家点开「聊一聊」时自动问候."""
        session = self.sessions.get(user_id)
        if session.greeted and session.state != ConversationState.NEW:
            return {"reply": "", "image_url": None, "file_path": None, "state": session.state.value}

        session.state = ConversationState.WAITING_QUERY
        session.greeted = True
        session.add_message("assistant", T.GREETING)
        self.sessions.save(session)
        return self._respond(session, T.GREETING)

    def _dispatch(self, session: UserSession, msg: str) -> dict:
        state = session.state

        if state == ConversationState.NEW:
            return self._on_new(session)

        if state == ConversationState.WAITING_QUERY:
            return self._on_query(session, msg)

        if state == ConversationState.CONFIRMING:
            return self._on_confirm(session, msg)

        if state == ConversationState.AWAITING_RECEIPT:
            return self._on_receipt(session, msg)

        # SEARCHING / DELIVERING 中间态，提示等待
        return self._respond(session, "正在处理中，请稍候…")

    def _on_new(self, session: UserSession) -> dict:
        session.state = ConversationState.WAITING_QUERY
        session.greeted = True
        reply = T.GREETING
        if session.messages and session.messages[-1]["role"] == "user":
            # 买家打招呼同时说了书名
            return self._on_query(session, session.messages[-1]["content"])
        return self._respond(session, reply)

    def _on_query(self, session: UserSession, msg: str) -> dict:
        session.state = ConversationState.SEARCHING

        context = session.messages[-3:] if len(session.messages) > 1 else []
        ctx_str = "\n".join(f"{m['role']}: {m['content']}" for m in context)

        keywords = self.llm.extract_keywords(msg, ctx_str)
        logger.info(f"[{session.user_id}] keywords={keywords}")

        candidates = self.search.search_by_keywords(keywords, limit=10)

        if not candidates:
            session.state = ConversationState.WAITING_QUERY
            return self._respond(session, T.NOT_FOUND)

        judgment = self.llm.judge_candidates(msg, candidates)

        if judgment["mode"] == "precise" and judgment["best"]:
            book = judgment["best"]
            session.pending_book = book.to_display()
            session.state = ConversationState.CONFIRMING
            return self._respond(
                session,
                T.format_confirm_prompt(session.pending_book),
                image_url=book.cover_url or None,
            )

        # top5 模式
        session.candidate_books = [c.to_display() for c in judgment["top5"]]
        session.state = ConversationState.CONFIRMING
        return self._respond(session, T.format_top5_list(session.candidate_books))

    def _on_confirm(self, session: UserSession, msg: str) -> dict:
        msg_lower = msg.lower().strip()

        # 否认 → 重新描述
        if any(w in msg_lower for w in DENY_WORDS):
            session.pending_book = None
            session.candidate_books = []
            session.state = ConversationState.WAITING_QUERY
            return self._respond(session, T.DENY_RETRY)

        # 从 top5 选序号
        if session.candidate_books and not session.pending_book:
            idx = self.llm.parse_selection(msg, len(session.candidate_books))
            if idx is not None:
                session.pending_book = session.candidate_books[idx]
            else:
                return self._respond(session, T.format_top5_list(session.candidate_books))

        # 确认购买
        if session.pending_book and any(w in msg_lower for w in CONFIRM_WORDS):
            return self._deliver(session)

        if session.pending_book:
            return self._respond(session, "请回复「是」确认，或「不是」重新描述。")

        return self._respond(session, T.DENY_RETRY)

    def _deliver(self, session: UserSession) -> dict:
        session.state = ConversationState.DELIVERING
        book = session.pending_book

        pdf_path = None
        pdf_url = book.get("pdf_url", "")

        if pdf_url:
            pdf_path = self.downloader.download(pdf_url)
            if not pdf_path:
                pdf_path = pdf_url  # 直接发链接

        session.state = ConversationState.AWAITING_RECEIPT
        session.delivered = True

        reply = T.DELIVERED
        if not pdf_path and not pdf_url:
            reply = "抱歉，这本书的 PDF 暂时无法获取，我会尽快处理，请稍候。"

        return self._respond(session, reply, file_path=pdf_path)

    def _on_receipt(self, session: UserSession, msg: str) -> dict:
        if any(w in msg.lower() for w in CONFIRM_WORDS):
            session.state = ConversationState.CLOSED
            return self._respond(session, "感谢确认收货！有需要随时找我～")
        return self._respond(session, T.RECEIPT_REMINDER)

    def _respond(self, session: UserSession, reply: str,
                 image_url: str = None, file_path: str = None) -> dict:
        return {
            "reply": reply,
            "image_url": image_url,
            "file_path": file_path,
            "state": session.state.value,
        }

    def cleanup(self):
        self.sessions.cleanup_expired()
