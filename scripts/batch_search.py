#!/usr/bin/env python3
"""Batch search CLI - search multiple books in parallel."""

import argparse
import csv
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from bookbot.searchers import BookSearcher
from bookbot.pricing.engine import PricingEngine
from bookbot.agent import BookbotAgent


def batch_search(queries: list[str], output_format: str = "text"):
    searcher = BookSearcher()
    pricer = PricingEngine()

    if output_format == "json":
        results = []
    else:
        print(f"\n{'='*60}")
        print(f"  📚 Batch Search - {len(queries)} queries")
        print(f"{'='*60}\n")

    found = 0
    for q in queries:
        best, all_results, path = searcher.find(q)
        status = "✅" if best else "❌"

        if output_format == "json":
            result = {
                "query": q,
                "found": best is not None,
                "source": path,
                "total_results": len(all_results),
            }
            if best:
                price = pricer.price(best.title, best.authors, best.isbn, best.pages)
                result.update({
                    "title": best.title,
                    "authors": best.authors,
                    "isbn": best.isbn,
                    "pages": best.pages,
                    "source_detail": best.source,
                    "download_url": best.download_url,
                    "price": price.final_price,
                    "price_category": price.category.value,
                })
            results.append(result)
        else:
            if best:
                found += 1
                price = pricer.price(best.title, best.authors, best.isbn, best.pages)
                print(f"  {status} [{path}] {best.title}")
                print(f"     作者: {', '.join(best.authors) if best.authors else 'N/A'}")
                print(f"     ISBN: {best.isbn} | 页数: {best.pages}")
                print(f"     来源: {best.source} | 置信度: {best.confidence:.2f}")
                print(f"     价格: ¥{price.final_price:.1f} ({price.category.value})")
                if best.download_url:
                    print(f"     PDF: {best.download_url}")
            else:
                print(f"  {status} [{path}] {q} — not found")
            print()

    if output_format == "json":
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print(f"  Summary: {found}/{len(queries)} found")


def main():
    parser = argparse.ArgumentParser(description="Batch book search")
    parser.add_argument("queries", nargs="*", help="Book titles/queries")
    parser.add_argument("-f", "--file", help="CSV/TSV file with book titles")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    queries = list(args.queries)

    # Load from file
    if args.file:
        with open(args.file, "r") as f:
            reader = csv.reader(f)
            for row in reader:
                if row:
                    queries.append(row[0].strip())

    if not queries:
        parser.print_help()
        sys.exit(1)

    # Remove duplicates while preserving order
    seen = set()
    unique = []
    for q in queries:
        if q not in seen:
            seen.add(q)
            unique.append(q)

    batch_search(unique, args.format)


if __name__ == "__main__":
    main()
