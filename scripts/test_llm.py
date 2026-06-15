#!/usr/bin/env python3
"""测试 LLM 连接和 token 消耗."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv()

from bookbot.enterprise.llm_client import LLMClient, VLMClient, get_total_tokens, get_session_usage


def test_deepseek():
    print("=" * 50)
    print("  测试 DeepSeek 文本模型")
    print(f"  模型: {os.getenv('LLM_MODEL', 'deepseek-chat')}")
    print("=" * 50)

    llm = LLMClient()
    if not llm.api_key:
        print("❌ LLM_API_KEY 未设置")
        return False

    # 测试1: 简单对话
    print("\n[1] 简单对话...")
    resp = llm.chat([{"role": "user", "content": "说'连接成功'两个字"}], max_tokens=20)
    print(f"    回复: {resp}")

    # 测试2: 关键词提取
    print("\n[2] 关键词提取...")
    from bookbot.pipeline.llm_orchestrator import LLMOrchestrator
    orch = LLMOrchestrator(llm=llm)
    kws = orch.extract_keywords("求一本C++ Primer第5版 Stanley Lippman")
    print(f"    关键词: {kws}")

    # 测试3: 候选判别
    print("\n[3] 候选判别...")
    from bookbot.pipeline.search_provider import BookCandidate
    candidates = [
        BookCandidate(title="C++ Primer 第5版", authors="Stanley Lippman", isbn="9780321714114"),
        BookCandidate(title="C++ Primer Plus", authors="Stephen Prata", isbn="9780321776402"),
    ]
    result = orch.judge_candidates("C++ Primer 第5版 Lippman", candidates)
    print(f"    模式: {result['mode']}, 置信度: {result['confidence']}")
    if result["best"]:
        print(f"    最佳: {result['best'].title}")

    # Token 统计
    print("\n" + "=" * 50)
    print("  Token 消耗统计")
    print("=" * 50)
    for i, u in enumerate(get_session_usage(), 1):
        print(f"  [{i}] {u.model}: 输入{u.prompt_tokens} + 输出{u.completion_tokens} "
              f"= {u.total_tokens} tokens (~¥{u.cost_estimate_cny:.4f})")

    total = get_total_tokens()
    print(f"\n  合计: {total['total']} tokens, 预估成本 ¥{total['cost_cny']:.4f}")
    print(f"  ✅ DeepSeek 测试通过\n")
    return True


def test_qwen_vlm():
    vlm_key = os.getenv("VLM_API_KEY", "")
    if not vlm_key:
        print("\n⏭️  跳过 Qwen-VL 测试（VLM_API_KEY 未设置）")
        print("   开通百炼后填入 .env 的 VLM_API_KEY 即可测试识图")
        return

    print("\n" + "=" * 50)
    print("  测试 Qwen-VL 识图模型")
    print(f"  模型: {os.getenv('VLM_MODEL', 'qwen3-vl-flash')}")
    print("=" * 50)

    vlm = VLMClient()
    # 用一本公开的书封面图测试
    test_url = "https://upload.wikimedia.org/wikipedia/commons/thumb/2/2f/C++_Primer_5th_Edition.jpg/220px-C++_Primer_5th_Edition.jpg"
    print(f"\n  识图 URL: {test_url[:60]}...")
    result = vlm.recognize_book_image(test_url)
    print(f"  识别结果: {result}")
    print("  ✅ Qwen-VL 测试完成\n")


if __name__ == "__main__":
    ok = test_deepseek()
    test_qwen_vlm()
    sys.exit(0 if ok else 1)
