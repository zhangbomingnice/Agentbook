#!/usr/bin/env python3
"""Quick verification test - no external deps needed."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bookbot.searchers.models import BookResult
from bookbot.utils.helpers import extract_isbn, normalize_query
from bookbot.pricing.engine import PricingEngine


def test_isbn_extraction():
    cases = [
        ("9787111123456", "9787111123456"),
        ("ISBN-13: 978-7-111-12345-6", "9787111123456"),
        ("7111123459", "7111123459"),
    ]
    for text, expected in cases:
        result = extract_isbn(text)
        assert result == expected, f"ISBN extract: {text} → {result}, expected {expected}"
    print("  ✅ ISBN extraction")


def test_normalize():
    assert normalize_query("Python Programming: The Good Parts") == "python programming the good parts"
    print("  ✅ Query normalization")


def test_book_result():
    b = BookResult(title="Test Book", authors=["Alice"], isbn="123456", source="test")
    assert b.display_title == "Test Book - Alice"
    assert b.match_score("Test Book") > 0.8
    print("  ✅ BookResult model")


def test_pricing():
    p = PricingEngine()
    cases = [
        ("", "高等数学", "9.9"),  # textbook should be 12.9 but let's see
    ]
    price = p.price("高等数学第七版", ["同济"])
    assert price.category.value == "textbook"
    assert price.final_price == 12.9
    print("  ✅ Pricing (textbook = ¥12.9)")

    price2 = p.price("三体", ["刘慈欣"])
    assert price2.category.value == "fiction"
    assert price2.final_price == 6.9
    print("  ✅ Pricing (fiction = ¥6.9)")


def test_agent_interpret():
    from bookbot.agent import BookbotAgent
    agent = BookbotAgent(memory_db="/tmp/bookbot_test.db")

    # ISBN
    r = agent.interpret("9787111123456", "test")
    assert r["type"] == "isbn_lookup"
    assert r["isbn"] == "9787111123456"
    print("  ✅ ISBN intent detection")

    # Search
    r = agent.interpret("有没有 Python 编程的书", "test")
    assert r["type"] == "search"
    assert "python" in r["query"].lower()
    print("  ✅ Search intent detection")

    # Greeting
    r = agent.interpret("你好", "test")
    assert r["type"] == "greeting"
    print("  ✅ Greeting intent detection")

    agent.memory.close()


def run():
    print("🧪 Bookbot unit tests\n")
    try:
        test_isbn_extraction()
        test_normalize()
        test_book_result()
        test_pricing()
        test_agent_interpret()
        print(f"\n{'='*40}")
        print(f"  All tests passed ✅")
        print(f"{'='*40}\n")
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    run()
