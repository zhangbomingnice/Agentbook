#!/usr/bin/env python3
"""Pricing test script."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bookbot.pricing.engine import PricingEngine

p = PricingEngine()
tests = [
    ("高等数学（上）第七版", "同济大学数学系"),
    ("Deep Learning", "Ian Goodfellow"),
    ("三体", "刘慈欣"),
    ("C++ Primer 第5版", "Stanley Lippman"),
    ("Python编程：从入门到实践", "Eric Matthes"),
    ("Design Patterns", "GoF"),
    ("活着", "余华"),
    ("Harry Potter", "J.K. Rowling"),
    ("绝版 初版 签名", "佚名"),
]

print(f"\n{'='*60}")
print(f"  💰 Pricing Engine Test")
print(f"{'='*60}\n")
print(f"  {'Title':<35} {'Price':>8}  {'Category':<12}")
print(f"  {'-'*35} {'-'*8}  {'-'*12}")

for title, author in tests:
    price_info = p.price(title, [author])
    print(f"  {title:<35} ¥{price_info.final_price:>7.1f}  {price_info.category.value:<12}")

print()
