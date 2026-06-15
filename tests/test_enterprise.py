#!/usr/bin/env python3
"""Enterprise Bookbot tests."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bookbot.enterprise.llm_client import LLMClient
from bookbot.enterprise.index import BookIndex, BookIndexEntry
from bookbot.enterprise.search import EnterpriseSearcher
from bookbot.enterprise.memory import SessionMemory, UserContext
from bookbot.enterprise.monitor import MetricsCollector, AlertManager


def test_llm_parse_intent():
    llm = LLMClient()
    # If no API key, skip
    if not llm.api_key:
        print("  ⚠️  LLM_API_KEY not set, skipping LLM tests")
        return

    result = llm.parse_intent("我要找《C++ Primer》这本书")
    assert "book_title" in result
    assert "keywords" in result
    print("  ✅ LLM intent parsing")


def test_index():
    index = BookIndex("/tmp/test_books.db")

    entry = BookIndexEntry(
        title="C++ Primer",
        authors="Stanley Lippman",
        isbn="9787121155352",
        year=2012,
        pages=936,
        source="openlibrary"
    )
    book_id = index.add_book(entry)
    assert book_id > 0
    print(f"  ✅ Book added (ID: {book_id})")

    # Search
    results = index.search("C++ Primer")
    assert len(results) > 0
    print(f"  ✅ Search found {len(results)} results")

    # Get by ISBN
    found = index.get_by_isbn("9787121155352")
    assert found is not None
    assert found.title == "C++ Primer"
    print("  ✅ ISBN lookup")

    # Stats
    stats = index.get_stats()
    assert stats["total"] >= 1
    print(f"  ✅ Stats: {stats}")


def test_memory():
    mem = SessionMemory("/tmp/test_sessions.db")

    ctx = mem.get_or_create("test_user_123")
    assert ctx.user_id == "test_user_123"
    print("  ✅ User context created")

    mem.add_message("test_user_123", "user", "我要找《三体》")
    mem.add_message("test_user_123", "assistant", "找到了，¥6.9")

    ctx2 = mem.get_or_create("test_user_123")
    assert len(ctx2.messages) == 2
    print("  ✅ Messages saved")

    context = ctx2.get_recent_context(5)
    assert "三体" in context
    print("  ✅ Context retrieval")


def test_monitor():
    m = MetricsCollector()

    m.record_request(100, success=True)
    m.record_request(200, success=False)
    m.record_llm_call(500)

    stats = m.get_stats(60)
    assert stats["total_requests"] == 2
    assert stats["error_count"] == 1
    assert stats["llm_calls"] == 1
    print("  ✅ Metrics collection")

    health = m.get_health()
    assert health["status"] in ["healthy", "degraded"]
    print(f"  ✅ Health: {health['status']}")


def test_search_pipeline():
    searcher = EnterpriseSearcher("/tmp/test_books.db")

    # Add a test book
    entry = BookIndexEntry(
        title="Test Book",
        authors="Test Author",
        isbn="1234567890",
        source="test"
    )
    searcher.index.add_book(entry)

    result = searcher.search("Test Book", "test_user")
    assert "best" in result
    assert "top5" in result
    print("  ✅ Search pipeline")


def main():
    print("🧪 Enterprise Bookbot Tests\n")

    tests = [
        ("Book Index", test_index),
        ("User Memory", test_memory),
        ("Monitoring", test_monitor),
        ("Search Pipeline", test_search_pipeline),
        ("LLM (if key set)", test_llm_parse_intent),
    ]

    for name, func in tests:
        print(f"\n{name}:")
        try:
            func()
        except Exception as e:
            print(f"  ❌ Error: {e}")

    print(f"\n{'=' * 40}")
    print("  Tests complete")
    print(f"{'=' * 40}\n")


if __name__ == "__main__":
    main()
