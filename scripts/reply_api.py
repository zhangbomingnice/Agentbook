#!/usr/bin/env python3
"""
Bookbot 回复 API - 供闲鱼机器人项目回调。

兼容 xianyu-auto-reply 等开源项目的 AI 回复接口格式：
  POST /xianyu/reply  →  返回自动回复内容

这样你可以：
  1. 部署 zhinianboke/xianyu-auto-reply 负责 WebSocket 消息收发
  2. 部署本 API 负责 Bookbot 智能回复逻辑
  3. 在闲鱼机器人后台配置回调 URL 指向本服务

Usage:
    pip install fastapi uvicorn
    python scripts/reply_api.py          # 启动在 :8080
    python scripts/reply_api.py --port 9001
"""

import argparse
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("bookbot.api")

try:
    from fastapi import FastAPI
    from pydantic import BaseModel
    import uvicorn
except ImportError:
    print("需要安装: pip install fastapi uvicorn")
    sys.exit(1)

from bookbot.pipeline.sales_agent import SalesAgent
from bookbot.enterprise.llm_client import get_total_tokens

app = FastAPI(title="Bookbot Reply API")
agent = SalesAgent()


class XianyuMessage(BaseModel):
    """闲鱼机器人标准回调格式."""
    msg_time: str = ""
    user_url: str = ""
    send_user_id: str = ""
    send_user_name: str = ""
    item_id: str = ""
    send_message: str = ""
    chat_id: str = ""


class SimpleMessage(BaseModel):
    """简化格式."""
    buyer_id: str
    message: str
    is_new_chat: bool = False


@app.get("/health")
def health():
    return {"status": "ok", "tokens": get_total_tokens()}


@app.post("/xianyu/reply")
def xianyu_reply(msg: XianyuMessage):
    """
    闲鱼机器人回调接口（兼容 xianyu-auto-reply / xianyuapis 格式）。

    在闲鱼机器人项目中配置:
      AUTO_REPLY.api.url = http://你的服务器:8080/xianyu/reply
    """
    buyer_id = msg.send_user_id or msg.send_user_name or msg.chat_id
    message = msg.send_message

    logger.info(f"[{buyer_id}] {message[:80]}")

    result = agent.handle_message(buyer_id, message)

    return {
        "code": 200,
        "data": {
            "send_msg": result["reply"],
            "file_path": result.get("file_path"),
            "image_url": result.get("image_url"),
            "state": result["state"],
        },
    }


@app.post("/bookbot/chat")
def bookbot_chat(msg: SimpleMessage):
    """Bookbot 自有简化接口."""
    if msg.is_new_chat:
        result = agent.handle_new_chat(msg.buyer_id)
    else:
        result = agent.handle_message(msg.buyer_id, msg.message)
    return result


@app.get("/bookbot/tokens")
def token_stats():
    """查看 LLM token 消耗（为定价提供数据）."""
    return get_total_tokens()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args()

    logger.info(f"Bookbot Reply API starting on :{args.port}")
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
