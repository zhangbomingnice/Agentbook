"""
Concurrent Search Engine - 企业级搜索引擎
支持并发搜索、缓存、结果聚合。
"""

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from bookbot.enterprise.llm_client import LLMClient
from bookbot.enterprise.index import BookIndex, BookIndexEntry
from bookbot.searchers import BookSearcher, BookResult

logger = logging.getLogger("bookbot.search")


class EnterpriseSearcher:
    """
    Enterprise-grade book search engine.

    Pipeline:
      1. LLM 意图解析
      2. LLM 关键词改写
      3. 本地索引搜索 + 多源网络搜索（并发）
      4. 去重 + 排序
      5. LLM Top 5 判别
      6. 返回最佳结果 + Top 5
    """

    def __init__(self, db_path: str = "data/books.db"):
        self.index = BookIndex(db_path)
        self.llm = LLMClient()
        self.searcher = BookSearcher()
        self.max_concurrent = 5

    def search(self, query: str, buyer_id: str = "") -> dict:
        """
        Main search entry point.

        Returns:
            {
                "best": BookResult,
                "top5": [BookResult],
                "keywords": [str],
                "intent": dict,
                "search_time_ms": int,
            }
        """
        start_time = time.time()

        # Step 1: LLM 意图解析
        intent = self.llm.parse_intent(query)
        logger.info(f"[{buyer_id}] Intent: {intent}")

        # Step 2: LLM 关键词改写
        keywords = self.llm.rewrite_keywords(query)
        if intent.get("keywords"):
            keywords = list(set(keywords + intent.get("keywords", [])))
        logger.info(f"[{buyer_id}] Keywords: {keywords}")

        # Step 3: 并发搜索（本地索引 + 多源网络）
        all_results = self._concurrent_search(keywords, buyer_id)

        # Step 4: 去重 + 排序
        deduped = self._deduplicate(all_results)
        top5 = deduped[:5]

        # Step 5: LLM 判别最佳匹配
        best = top5[0] if top5 else None
        if len(top5) > 1:
            judge_result = self.llm.judge_best_match(query, [
                {
                    "title": r.title,
                    "authors": r.authors,
                    "isbn": r.isbn,
                    "source": r.source
                } for r in top5
            ])
            idx_result = judge_result.get("best", {})
            if isinstance(idx_result, dict) and "title" in idx_result:
                # judge 返回的是 dict，映射回 BookResult
                for r in top5:
                    if r.title == idx_result.get("title"):
                        best = r
                        break
            elif isinstance(idx_result, BookResult):
                best = idx_result

        elapsed = int((time.time() - start_time) * 1000)
        logger.info(f"[{buyer_id}] Search completed in {elapsed}ms, {len(top5)} results")

        return {
            "best": best,
            "top5": top5,
            "keywords": keywords,
            "intent": intent,
            "search_time_ms": elapsed,
        }

    def _concurrent_search(self, keywords: list[str], buyer_id: str) -> list[BookResult]:
        """Search multiple sources concurrently."""
        all_results = []

        # Search local index first
        for kw in keywords[:3]:
            local_results = self.index.search(kw, limit=5)
            for r in local_results:
                all_results.append(BookResult(
                    title=r.title,
                    authors=r.authors.split(",") if r.authors else [],
                    isbn=r.isbn,
                    year=str(r.year),
                    publisher=r.publisher,
                    pages=r.pages,
                    source=r.source,
                    pdf_url=r.pdf_url,
                    confidence=0.9,
                ))

        # Search external sources in parallel
        with ThreadPoolExecutor(max_workers=self.max_concurrent) as executor:
            futures = {}
            for kw in keywords[:3]:
                future = executor.submit(self._search_single, kw, buyer_id)
                futures[future] = kw

            for future in as_completed(futures):
                try:
                    results = future.result(timeout=15)
                    if results:
                        all_results.extend(results)
                except Exception as e:
                    logger.warning(f"Search error: {e}")

        return all_results

    def _search_single(self, query: str, buyer_id: str) -> list[BookResult]:
        """Search a single keyword."""
        best, all_results, path = self.searcher.find(query, buyer_id)
        return all_results

    def _deduplicate(self, results: list[BookResult]) -> list[BookResult]:
        """Remove duplicates by ISBN or title similarity."""
        seen = {}
        for r in results:
            key = r.isbn if r.isbn else r.title.lower().strip()
            if key not in seen or r.confidence > seen[key].confidence:
                seen[key] = r
        return list(seen.values())
