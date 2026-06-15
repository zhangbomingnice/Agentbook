"""
LLM 编排器 - 只负责理解买家意图和判别结果，不负责检索。

职责：
1. 从买家描述提取搜索关键词
2. 用极简候选列表判别 Top1 或 Top5
"""

import json
import logging
import re
from typing import Optional

from bookbot.enterprise.llm_client import LLMClient
from bookbot.pipeline.search_provider import BookCandidate

logger = logging.getLogger("bookbot.llm_orchestrator")


class LLMOrchestrator:
    """LLM 只做理解和判断，搜索交给 Python."""

    def __init__(self, llm: LLMClient = None):
        self.llm = llm or LLMClient()

    def extract_keywords(self, user_message: str, context: str = "") -> list[str]:
        """
        从买家描述提取搜索关键词。
        描述详细时优先用原始描述。
        """
        # 描述足够详细时，直接用原话 + LLM 补充
        if len(user_message) > 15 and any(c.isalpha() or '\u4e00' <= c <= '\u9fff' for c in user_message):
            base_keywords = [user_message.strip()]
        else:
            base_keywords = []

        prompt = f"""从买家描述中提取书籍搜索关键词。

买家说："{user_message}"
{f'近期对话：{context}' if context else ''}

返回 JSON 数组，3-5个搜索关键词。包含：书名、作者、版本、ISBN片段。
如果买家描述已经很详细，第一个关键词用买家原话。
只返回 JSON 数组，如 ["C++ Primer 第5版", "Stanley Lippman C++"]"""

        resp = self.llm.chat([{"role": "user", "content": prompt}], temperature=0.2, max_tokens=200)
        if resp:
            try:
                arr = re.search(r'\[[^\]]+\]', resp, re.DOTALL)
                if arr:
                    kws = json.loads(arr.group())
                    merged = list(dict.fromkeys(base_keywords + kws))  # 去重保序
                    return merged[:5]
            except Exception:
                pass

        return base_keywords or [user_message]

    def judge_candidates(
        self, user_query: str, candidates: list[BookCandidate]
    ) -> dict:
        """
        判别最佳匹配。返回:
        {
            "mode": "precise" | "top5",
            "best": BookCandidate | None,
            "top5": [BookCandidate],
            "confidence": float,
        }
        """
        if not candidates:
            return {"mode": "none", "best": None, "top5": [], "confidence": 0}

        if len(candidates) == 1:
            return {"mode": "precise", "best": candidates[0], "top5": candidates, "confidence": 0.8}

        compact = [c.to_compact(i + 1) for i, c in enumerate(candidates[:10])]
        compact_json = json.dumps(compact, ensure_ascii=False)

        prompt = f"""买家要找："{user_query}"

候选（极简格式，t=书名,a=作者,e=版本,p=出版社,y=年份,isbn,pg=页数）：
{compact_json}

判断：
- 如果某个候选高度匹配(confidence>=0.85)，返回 {{"mode":"precise","best_index":N,"confidence":0.0-1.0}}
- 否则返回 {{"mode":"top5","best_index":N,"confidence":0.0-1.0}}
只返回 JSON。"""

        resp = self.llm.chat([{"role": "user", "content": prompt}], temperature=0.1, max_tokens=150)
        if resp:
            try:
                m = re.search(r'\{[^}]+\}', resp)
                if m:
                    result = json.loads(m.group())
                    idx = result.get("best_index", 1) - 1
                    conf = result.get("confidence", 0.5)
                    mode = result.get("mode", "top5")
                    if 0 <= idx < len(candidates):
                        best = candidates[idx]
                        if conf >= 0.85 or mode == "precise":
                            return {"mode": "precise", "best": best, "top5": candidates[:5], "confidence": conf}
                        return {"mode": "top5", "best": best, "top5": candidates[:5], "confidence": conf}
            except Exception as e:
                logger.warning(f"Judge parse error: {e}")

        return {"mode": "top5", "best": candidates[0], "top5": candidates[:5], "confidence": 0.3}

    def parse_selection(self, message: str, max_index: int) -> Optional[int]:
        """解析买家选择的序号，如 '1' '选2' '第二个'."""
        msg = message.strip()
        # 纯数字
        if msg.isdigit():
            n = int(msg)
            if 1 <= n <= max_index:
                return n - 1
        # 中文序号
        cn_map = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5}
        for cn, n in cn_map.items():
            if f"第{cn}" in msg or f"{cn}" in msg:
                if n <= max_index:
                    return n - 1
        m = re.search(r'[选要]\s*(\d)', msg)
        if m:
            n = int(m.group(1))
            if 1 <= n <= max_index:
                return n - 1
        return None
