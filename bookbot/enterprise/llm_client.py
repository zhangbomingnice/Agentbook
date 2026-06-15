"""
LLM Client - 支持 DeepSeek / Qwen(百炼) / StepFun / OpenAI
按 token 计费，记录每次调用的 token 消耗。
"""

import json
import logging
import os
import time
from dataclasses import dataclass, field
from typing import Optional
import requests

logger = logging.getLogger("bookbot.llm")


@dataclass
class TokenUsage:
    """单次 LLM 调用的 token 统计."""
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    @property
    def cost_estimate_cny(self) -> float:
        """粗略成本估算（元），按常见单价."""
        rates = {
            "deepseek-chat": (0.001, 0.002),      # ¥/1K tokens 输入/输出
            "qwen-turbo": (0.0003, 0.0006),
            "qwen-flash": (0.0002, 0.0002),
            "qwen3-vl-flash": (0.0002, 0.0015),
            "step-1-8k": (0.005, 0.005),
        }
        inp, out = rates.get(self.model, (0.001, 0.002))
        return (self.prompt_tokens * inp + self.completion_tokens * out) / 1000


# 全局 token 统计（进程内累计）
_session_usage: list[TokenUsage] = []


def get_session_usage() -> list[TokenUsage]:
    return list(_session_usage)


def get_total_tokens() -> dict:
    total = {"prompt": 0, "completion": 0, "total": 0, "cost_cny": 0.0}
    for u in _session_usage:
        total["prompt"] += u.prompt_tokens
        total["completion"] += u.completion_tokens
        total["total"] += u.total_tokens
        total["cost_cny"] += u.cost_estimate_cny
    return total


class LLMClient:
    """统一的 LLM 客户端，支持多 provider，OpenAI 兼容格式。"""

    PROVIDER_DEFAULTS = {
        "deepseek": {
            "api_base": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
        },
        "qwen": {
            "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen-turbo",
        },
        "stepfun": {
            "api_base": "https://api.stepfun.com/v1",
            "model": "step-1-8k",
        },
        "openai": {
            "api_base": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
        },
    }

    def __init__(self, provider: str = None, api_key: str = None,
                 api_base: str = None, model: str = None):
        self.provider = (provider or os.getenv("LLM_PROVIDER", "deepseek")).lower()
        defaults = self.PROVIDER_DEFAULTS.get(self.provider, self.PROVIDER_DEFAULTS["deepseek"])
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.api_base = api_base or os.getenv("LLM_API_BASE", "") or defaults["api_base"]
        self.model = model or os.getenv("LLM_MODEL", "") or defaults["model"]
        self.timeout = int(os.getenv("LLM_TIMEOUT", "30"))

        if not self.api_key:
            logger.warning("LLM_API_KEY not set, LLM features disabled")

    def chat(self, messages: list[dict], temperature: float = 0.3,
             max_tokens: int = 500, retries: int = 3) -> Optional[str]:
        """发送 chat completion 请求，记录 token 消耗."""
        if not self.api_key:
            return None

        url = f"{self.api_base.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        for attempt in range(retries):
            try:
                resp = requests.post(url, headers=headers, json=data, timeout=self.timeout)
                resp.raise_for_status()
                result = resp.json()

                usage_data = result.get("usage", {})
                usage = TokenUsage(
                    model=self.model,
                    provider=self.provider,
                    prompt_tokens=usage_data.get("prompt_tokens", 0),
                    completion_tokens=usage_data.get("completion_tokens", 0),
                    total_tokens=usage_data.get("total_tokens", 0),
                )
                _session_usage.append(usage)
                logger.info(
                    f"LLM [{self.model}] tokens: {usage.prompt_tokens}+{usage.completion_tokens}"
                    f"={usage.total_tokens} (~¥{usage.cost_estimate_cny:.4f})"
                )

                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                return content.strip()
            except requests.exceptions.Timeout:
                logger.warning(f"LLM timeout (attempt {attempt + 1}/{retries})")
                time.sleep(2 ** attempt)
            except Exception as e:
                logger.error(f"LLM error: {e} (attempt {attempt + 1}/{retries})")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)

        return None

    # ── Shortcut methods ──
    def parse_intent(self, user_message: str) -> dict:
        prompt = f"""Parse the user's book request into structured JSON.

User message: "{user_message}"

Extract and return ONLY a JSON object with these fields:
- "book_title": The book title (best guess)
- "author": Author name if mentioned
- "edition": Edition info like "5th edition", "第5版"
- "isbn": ISBN if present
- "keywords": Array of search keywords for finding this book
- "confidence": 0.0-1.0, how confident you are about the title

Return ONLY the JSON, no markdown, no explanation."""

        resp = self.chat([{"role": "user", "content": prompt}], temperature=0.1, max_tokens=300)
        if not resp:
            return {"book_title": user_message, "keywords": [user_message], "confidence": 0.3}

        try:
            import re
            json_match = re.search(r'\{[^}]*"book_title"[^}]*\}', resp, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return json.loads(resp)
        except Exception:
            return {"book_title": user_message, "keywords": [user_message], "confidence": 0.3}

    def rewrite_keywords(self, original_query: str) -> list[str]:
        prompt = f"""Given a book search query, generate 3-5 keyword variations for searching.

Original query: "{original_query}"

Return ONLY a JSON array of strings, no explanation."""

        resp = self.chat([{"role": "user", "content": prompt}], temperature=0.5, max_tokens=300)
        if not resp:
            return [original_query]

        try:
            import re
            arr_match = re.search(r'\[[^\]]*\]', resp, re.DOTALL)
            if arr_match:
                return json.loads(arr_match.group())[:5]
        except Exception:
            pass
        return [original_query]

    def judge_best_match(self, user_query: str, candidates: list[dict]) -> dict:
        candidates_text = "\n".join([
            f"[{i+1}] {c.get('title', '')} - {', '.join(c.get('authors', []))} "
            f"(ISBN: {c.get('isbn', 'N/A')})"
            for i, c in enumerate(candidates[:5])
        ])

        prompt = f"""User is looking for: "{user_query}"

Candidates:
{candidates_text}

Return ONLY JSON: {{"best_index": 1-5, "reason": "brief", "confidence": 0.0-1.0}}"""

        resp = self.chat([{"role": "user", "content": prompt}], temperature=0.1, max_tokens=200)
        if resp:
            try:
                import re
                json_match = re.search(r'\{[^}]*"best_index"[^}]*\}', resp, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                    idx = result.get("best_index", 1) - 1
                    if 0 <= idx < len(candidates):
                        return {
                            "best": candidates[idx],
                            "reason": result.get("reason", ""),
                            "confidence": result.get("confidence", 0.5),
                        }
            except Exception:
                pass

        return {"best": candidates[0], "reason": "fallback", "confidence": 0.3}


class VLMClient(LLMClient):
    """多模态识图客户端 - Qwen-VL 系列，按 token 计费."""

    def __init__(self):
        provider = os.getenv("VLM_PROVIDER", "qwen").lower()
        super().__init__(
            provider=provider,
            api_key=os.getenv("VLM_API_KEY", ""),
            api_base=os.getenv("VLM_API_BASE", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
            model=os.getenv("VLM_MODEL", "qwen3-vl-flash"),
        )

    def recognize_book_image(self, image_url: str) -> dict:
        """识别书籍封面/截图，返回书名作者等信息."""
        prompt = """识别这张图片中的书籍信息，返回 JSON：
{"title":"","authors":"","edition":"","isbn":"","publisher":"","confidence":0.0-1.0}
只返回 JSON。"""

        messages = [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": image_url}},
                {"type": "text", "text": prompt},
            ],
        }]
        resp = self.chat(messages, temperature=0.1, max_tokens=300)
        if not resp:
            return {"title": "", "confidence": 0}
        try:
            import re
            m = re.search(r'\{[^}]+\}', resp, re.DOTALL)
            if m:
                return json.loads(m.group())
        except Exception:
            pass
        return {"title": resp[:100], "confidence": 0.5}
