#!/usr/bin/env python3
"""
测试住宅 IP 能否通过闲鱼 Token 刷新风控。
用与机器人完全一致的 mtop 签名逻辑，从本机发起请求。
"""

import hashlib
import json
import time
from pathlib import Path

import requests

PROJECT_DIR = Path(__file__).resolve().parent
COOKIE_JSON = PROJECT_DIR / "xianyu_cookies.json"

TOKEN_API = "https://h5api.m.goofish.com/h5/mtop.taobao.idlemessage.pc.login.token/1.0/"
APP_KEY = "34839810"
DEVICE_ID = "BomingMacTest-0001-4a8b-9c2d-000000000001"


def generate_sign(t: str, token: str, data: str) -> str:
    msg = f"{token}&{t}&{APP_KEY}&{data}"
    return hashlib.md5(msg.encode("utf-8")).hexdigest()


def build_cookie_string(cookies: list[dict]) -> str:
    parts, seen = [], set()
    for c in cookies:
        domain = c.get("domain", "")
        name, value = c.get("name", ""), c.get("value", "")
        if not name or not value or name in seen:
            continue
        if not any(k in domain for k in ("goofish", "taobao", "alibaba")):
            continue
        seen.add(name)
        parts.append(f"{name}={value}")
    return "; ".join(parts)


def get_h5_token(cookie_string: str) -> str:
    for part in cookie_string.split("; "):
        if part.startswith("_m_h5_tk="):
            return part[len("_m_h5_tk="):].split("_")[0]
    return ""


def call_token_refresh(cookie_string: str, h5_token: str, label: str):
    timestamp = str(int(time.time() * 1000))
    data_val = json.dumps(
        {"appKey": "444e9908a51d1cb236a27862abc769c9", "deviceId": DEVICE_ID},
        separators=(",", ":"),
    )
    sign = generate_sign(timestamp, h5_token, data_val)
    params = {
        "jsv": "2.7.2",
        "appKey": APP_KEY,
        "t": timestamp,
        "sign": sign,
        "v": "1.0",
        "type": "originaljson",
        "accountSite": "xianyu",
        "dataType": "json",
        "timeout": "20000",
        "api": "mtop.taobao.idlemessage.pc.login.token",
        "sessionOption": "AutoLoginOnly",
        "spm_cnt": "a21ybx.im.0.0",
    }
    headers = {
        "accept": "application/json",
        "content-type": "application/x-www-form-urlencoded",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36",
        "referer": "https://www.goofish.com/",
        "origin": "https://www.goofish.com",
        "cookie": cookie_string,
    }
    resp = requests.post(TOKEN_API, params=params, data={"data": data_val}, headers=headers, timeout=30)
    try:
        res_json = resp.json()
    except Exception:
        res_json = {"raw": resp.text[:300]}
    ret = res_json.get("ret", [])
    print(f"[{label}] HTTP {resp.status_code}  ret={ret}")
    punish_url = (res_json.get("data") or {}).get("url")
    if punish_url:
        print(f"        滑块验证URL:\n        {punish_url}")
    return res_json


def classify(ret) -> str:
    text = " ".join(ret) if isinstance(ret, list) else str(ret)
    if "SUCCESS" in text:
        return "✅ 成功（住宅IP可以过风控！）"
    if "FAIL_SYS_USER_VALIDATE" in text or "RGV587" in text:
        return "❌ 弹滑块/风控拦截（此IP被风控）"
    if "TOKEN" in text.upper() and "EXPIRED" in text.upper():
        return "⚠️ h5 token 过期（这是正常握手，需用返回的新token重试）"
    return f"❓ 其他: {text}"


def main():
    print("=" * 60)
    print("  住宅 IP 风控测试（本机直连闲鱼 Token API）")
    print("=" * 60)

    cookies = json.loads(COOKIE_JSON.read_text(encoding="utf-8"))
    cookie_string = build_cookie_string(cookies)
    h5_token = get_h5_token(cookie_string)
    print(f"Cookie 字段数: {cookie_string.count('=')}, h5_token: {h5_token[:12]}...\n")

    session_cookie = cookie_string
    last = None
    for i in range(2):
        res = call_token_refresh(session_cookie, h5_token, f"尝试{i+1}")
        last = res
        ret = res.get("ret", [])
        verdict = classify(ret)
        print(f"        {verdict}\n")
        if "EXPIRED" in (" ".join(ret) if isinstance(ret, list) else "").upper():
            data = res.get("data", {})
            new_tk = data.get("_m_h5_tk") or ""
            if new_tk:
                h5_token = new_tk.split("_")[0]
                session_cookie = session_cookie + f"; _m_h5_tk={new_tk}"
                continue
        break

    print("=" * 60)
    print("结论:")
    ret = last.get("ret", []) if last else []
    print("  " + classify(ret))
    print("=" * 60)


if __name__ == "__main__":
    main()
