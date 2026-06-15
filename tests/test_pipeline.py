#!/usr/bin/env python3
"""销售流水线单元测试 - 无需网络和 LLM."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bookbot.pipeline.states import ConversationState, CONFIRM_WORDS, DENY_WORDS
from bookbot.pipeline.session import SessionStore, UserSession, MAX_ROUNDS, TTL_SECONDS
from bookbot.pipeline.search_provider import BookCandidate, StubLibrarySearch
from bookbot.pipeline import templates as T


def test_states():
    assert ConversationState.NEW.value == "new"
    assert "是" in CONFIRM_WORDS
    assert "不是" in DENY_WORDS
    print("  ✅ states")


def test_session_expiry():
    import time
    s = UserSession(user_id="u1")
    s.round_count = MAX_ROUNDS + 1
    assert s.is_expired()

    s2 = UserSession(user_id="u2")
    s2.last_active = time.time() - TTL_SECONDS - 1
    assert s2.is_expired()
    print("  ✅ session expiry")


def test_session_store():
    db = "/tmp/bookbot_pipeline_test.db"
    if os.path.exists(db):
        os.remove(db)
    store = SessionStore(db)
    s = store.get("buyer_1")
    assert s.state == ConversationState.NEW
    s.state = ConversationState.WAITING_QUERY
    s.greeted = True
    store.save(s)
    s2 = store.get("buyer_1")
    assert s2.state == ConversationState.WAITING_QUERY
    assert s2.greeted
    print("  ✅ session store")


def test_book_candidate_compact():
    c = BookCandidate(title="C++ Primer", authors="Lippman", isbn="9780321714114", pages=976)
    compact = c.to_compact(1)
    assert compact["t"] == "C++ Primer"
    assert compact["i"] == 1
    assert len(compact) <= 8  # 极简
    print("  ✅ compact format")


def test_stub_search():
    stub = StubLibrarySearch()
    assert stub.search_by_keywords(["python"]) == []
    print("  ✅ stub search")


def test_templates():
    book = {"title": "测试书", "authors": "作者A", "isbn": "123"}
    card = T.format_confirm_prompt(book)
    assert "测试书" in card
    assert "是" in card
    print("  ✅ templates")


def test_greeting_flow():
    db = "/tmp/bookbot_greeting_test.db"
    if os.path.exists(db):
        os.remove(db)

    from bookbot.pipeline.sales_agent import SalesAgent
    agent = SalesAgent(session_db=db)

    r = agent.handle_new_chat("buyer_x")
    assert "书名" in r["reply"]
    assert r["state"] == "waiting_query"

    r2 = agent.handle_message("buyer_x", "不是")
    assert r2["state"] in ("waiting_query", "confirming")
    print("  ✅ greeting flow")


def run():
    print("🧪 Pipeline tests\n")
    test_states()
    test_session_expiry()
    test_session_store()
    test_book_candidate_compact()
    test_stub_search()
    test_templates()
    test_greeting_flow()
    print(f"\n{'='*40}")
    print("  All pipeline tests passed ✅")
    print(f"{'='*40}\n")


if __name__ == "__main__":
    run()
