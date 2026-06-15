#!/usr/bin/env python3
"""Patch xianyu-auto-reply to call Bookbot API."""
from pathlib import Path

p = Path("/opt/xianyu-auto-reply/XianyuAutoAsync.py")
text = p.read_text()

old = """                    else:
                        # 3. 最后尝试AI回复
                        reply = await self.get_ai_reply(send_user_name, send_user_id, send_message, item_id, chat_id)
                        if reply:
                            reply_source = 'AI'"""

new = """                    else:
                        # 3. 最后尝试 Bookbot API 或 AI回复
                        api_conf = AUTO_REPLY.get('api', {})
                        if api_conf.get('enabled'):
                            reply = await self.get_api_reply(
                                msg_time, '', send_user_id, send_user_name,
                                item_id, send_message, chat_id
                            )
                            if reply:
                                reply_source = 'Bookbot'
                        if not reply:
                            reply = await self.get_ai_reply(send_user_name, send_user_id, send_message, item_id, chat_id)
                            if reply:
                                reply_source = 'AI'"""

if old not in text:
    print("PATCH_FAIL")
    raise SystemExit(1)

p.write_text(text.replace(old, new, 1))
print("PATCH_OK")
