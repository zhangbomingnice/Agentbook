#!/usr/bin/env python3
"""
在 Mac 本地获取闲鱼 Cookie，并同步到服务器上的闲鱼机器人。
使用项目虚拟环境 + 系统 Chrome，无需下载 Playwright 浏览器。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
VENV_PYTHON = PROJECT_DIR / ".venv" / "bin" / "python"
COOKIE_JSON = PROJECT_DIR / "xianyu_cookies.json"
COOKIE_STRING = PROJECT_DIR / "xianyu_cookie_string.txt"
SERVER_HOST = os.getenv("BOOKBOT_SERVER_HOST", "101.132.104.233")
SERVER_USER = os.getenv("BOOKBOT_SERVER_USER", "root")
SERVER_PASSWORD = os.getenv("BOOKBOT_SERVER_PASSWORD", "")
XIANYU_ACCOUNT_ID = os.getenv("XIANYU_ACCOUNT_ID", "2201443516451")


def ensure_playwright():
    """确保 playwright 已安装在项目虚拟环境中。"""
    python = str(VENV_PYTHON if VENV_PYTHON.exists() else Path(sys.executable))

    try:
        subprocess.run(
            [python, "-c", "from playwright.sync_api import sync_playwright"],
            check=True,
            capture_output=True,
        )
        return python
    except subprocess.CalledProcessError:
        print("正在向项目虚拟环境安装 playwright...")
        subprocess.run([python, "-m", "pip", "install", "playwright", "paramiko"], check=True)
        return python


def cookies_to_string(cookies: list[dict]) -> str:
    """把 Playwright Cookie 列表转成闲鱼机器人接受的字符串格式。"""
    parts = []
    seen = set()
    for cookie in cookies:
        domain = cookie.get("domain", "")
        name = cookie.get("name", "")
        value = cookie.get("value", "")
        if not name or not value:
            continue
        if not any(k in domain for k in ("goofish", "taobao", "alibaba", "mmstat", "tanx")):
            continue
        if name in seen:
            continue
        seen.add(name)
        parts.append(f"{name}={value}")
    return "; ".join(parts)


def load_cookies_from_file(path: Path) -> tuple[list[dict], str]:
    """从 JSON 文件加载 Cookie。"""
    cookies = json.loads(path.read_text(encoding="utf-8"))
    cookie_string = cookies_to_string(cookies)
    if len(cookie_string) < 50:
        raise RuntimeError("Cookie 内容过短，请确认文件内容完整")
    return cookies, cookie_string


def collect_cookies(python: str) -> tuple[list[dict], str]:
    """打开浏览器让用户扫码，返回 cookie 列表和字符串。"""
    output_file = PROJECT_DIR / ".cookie_capture.json"
    script = f'''
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

output_file = Path({json.dumps(str(output_file))})

with sync_playwright() as p:
    try:
        browser = p.chromium.launch(channel="chrome", headless=False)
    except Exception:
        browser = p.chromium.launch(headless=False)
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        viewport={{"width": 1280, "height": 800}},
    )
    page = context.new_page()
    page.goto("https://www.goofish.com", wait_until="domcontentloaded", timeout=60000)
    print("请在打开的 Chrome 窗口中扫码登录闲鱼，登录成功后回到终端按回车...", flush=True)
    input()
    page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2000)
    cookies = context.cookies()
    browser.close()
    output_file.write_text(json.dumps(cookies, ensure_ascii=False), encoding="utf-8")
'''
    print("1. 正在打开 Chrome 浏览器...")
    print("2. 请扫码登录闲鱼")
    print()
    result = subprocess.run([python, "-c", script], text=True)
    if result.returncode != 0:
        raise RuntimeError("浏览器采集 Cookie 失败")
    if not output_file.exists():
        raise RuntimeError("未获取到 Cookie，请确认已成功登录")
    cookies = json.loads(output_file.read_text(encoding="utf-8"))
    cookie_string = cookies_to_string(cookies)
    if len(cookie_string) < 50:
        raise RuntimeError("Cookie 内容过短，可能未登录成功，请重试")
    return cookies, cookie_string


def upload_and_apply(cookie_string: str, cookies: list[dict] | None = None) -> None:
    """上传 Cookie 到服务器并写入闲鱼机器人数据库。"""
    if not SERVER_PASSWORD:
        print("⚠️  未设置 BOOKBOT_SERVER_PASSWORD，跳过自动上传")
        print(f"   Cookie 字符串已保存: {COOKIE_STRING}")
        print("   请手动在管理后台 http://localhost:8090 更新账号 Cookie")
        return

    import paramiko

    print(f"3. 正在上传 Cookie 到服务器 {SERVER_HOST}...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(SERVER_HOST, username=SERVER_USER, password=SERVER_PASSWORD, timeout=20)

    remote_json = "/tmp/xianyu_cookies.json"
    remote_string = "/tmp/xianyu_cookie_string.txt"
    sftp = ssh.open_sftp()
    with sftp.file(remote_string, "w") as f:
        f.write(cookie_string)
    if cookies:
        with sftp.file(remote_json, "w") as f:
            f.write(json.dumps(cookies, ensure_ascii=False, indent=2))
    remote_script = "/tmp/update_xianyu_cookie.py"
    script_body = f"""import sys
sys.path.insert(0, '/opt/xianyu-auto-reply')
from db_manager import db_manager
import cookie_manager

cid = {json.dumps(XIANYU_ACCOUNT_ID)}
with open({json.dumps(remote_string)}, 'r', encoding='utf-8') as f:
    cookie_value = f.read().strip()

ok = db_manager.update_cookie_account_info(cid, cookie_value=cookie_value)
if not ok:
    raise SystemExit('update_cookie_account_info failed')

try:
    db_manager.set_cookie_qr_login_grace_until(cid, 0)
except Exception:
    pass

if cookie_manager.manager:
    cookie_manager.manager.update_cookie(cid, cookie_value, save_to_db=False)

print('COOKIE_UPDATED')
"""
    with sftp.file(remote_script, "w") as f:
        f.write(script_body)
    sftp.close()

    stdin, stdout, stderr = ssh.exec_command(
        f"/opt/xianyu-auto-reply/venv/bin/python {remote_script}"
    )
    out = stdout.read().decode()
    err = stderr.read().decode()
    ssh.close()

    if "COOKIE_UPDATED" not in out:
        print("⚠️  服务器写入失败，请手动在管理后台更新 Cookie")
        if err:
            print(err[-500:])
        return

    print("✅ Cookie 已写入闲鱼机器人，账号任务已重启")
    print(f"   账号 ID: {XIANYU_ACCOUNT_ID}")
    print("   等待 1-2 分钟后刷新运行态总览页面")


def main():
    print("=" * 60)
    print("  闲鱼 Cookie 自动获取工具")
    print("=" * 60)
    print()

    if not VENV_PYTHON.exists():
        print("❌ 未找到项目虚拟环境，请先运行:")
        print("   python3 -m venv .venv")
        print("   .venv/bin/pip install playwright paramiko")
        sys.exit(1)

    if len(sys.argv) > 1:
        cookies, cookie_string = load_cookies_from_file(Path(sys.argv[1]))
        print(f"从文件加载 Cookie: {sys.argv[1]}")
    else:
        python = ensure_playwright()
        cookies, cookie_string = collect_cookies(python)

    COOKIE_JSON.write_text(json.dumps(cookies, ensure_ascii=False, indent=2), encoding="utf-8")
    COOKIE_STRING.write_text(cookie_string, encoding="utf-8")

    print()
    print(f"✅ Cookie 已保存: {COOKIE_JSON}")
    print(f"✅ Cookie 字符串: {COOKIE_STRING}")
    print(f"   共 {len(cookies)} 条，有效字段 {cookie_string.count('=')} 个")
    print()

    upload_and_apply(cookie_string, cookies)

    print()
    print("=" * 60)
    print("  完成！")
    print("=" * 60)
    print()
    print("下一步:")
    print("  1. ssh -L 8090:127.0.0.1:8090 root@101.132.104.233")
    print("  2. 打开 http://localhost:8090 查看运行态总览")
    print("  3. 确认 4/4 链路就绪后，用另一个账号发消息测试自动回复")


if __name__ == "__main__":
    main()
