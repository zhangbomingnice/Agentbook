#!/usr/bin/env python3
"""
在本地 Mac 上运行，保存闲鱼 Cookie 到服务器
"""

import asyncio
import json
import os
import sys
import paramiko
from playwright.async_api import async_playwright

# 服务器配置（从环境变量读取，避免硬编码密码）
SERVER_HOST = os.getenv("BOOKBOT_SERVER_HOST", "101.132.104.233")
SERVER_USER = os.getenv("BOOKBOT_SERVER_USER", "root")
SERVER_PASSWORD = os.getenv("BOOKBOT_SERVER_PASSWORD", "")
SERVER_COOKIE_PATH = os.getenv("BOOKBOT_COOKIE_PATH", "/opt/bookbot/xianyu_cookies.json")

async def save_and_upload_cookie():
    """在本地打开浏览器，登录后上传 Cookie 到服务器"""

    print("🚀 启动本地浏览器进行闲鱼登录...")

    async with async_playwright() as p:
        # 启动本地浏览器
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            viewport={"width": 1280, "height": 800}
        )

        page = await context.new_page()

        try:
            print("📱 正在打开闲鱼登录页面...")
            await page.goto("https://www.goofish.com/", wait_until="networkidle", timeout=30000)

            print("⏳ 请在浏览器中扫码登录闲鱼...")
            print("🔍 登录成功后，按回车键继续...")

            # 等待用户输入确认
            input("按回车键继续...")

            print("🍪 正在获取 Cookie...")

            # 获取 Cookie
            cookies = await context.cookies()

            print(f"📊 共获取 {len(cookies)} 个 Cookie")

            # 保存到本地临时文件
            temp_cookie_file = "/tmp/xianyu_cookies.json"
            with open(temp_cookie_file, "w") as f:
                json.dump(cookies, f, indent=2)

            print(f"📁 Cookie 已保存到本地: {temp_cookie_file}")

            # 上传到服务器
            print(f"📤 正在上传 Cookie 到服务器 {SERVER_HOST}...")

            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            try:
                if not SERVER_PASSWORD:
                print("❌ 请设置环境变量 BOOKBOT_SERVER_PASSWORD")
                return False

            ssh.connect(SERVER_HOST, username=SERVER_USER, password=SERVER_PASSWORD)

                # 使用 SFTP 上传文件
                sftp = ssh.open_sftp()
                sftp.put(temp_cookie_file, SERVER_COOKIE_PATH)
                sftp.close()

                print(f"✅ Cookie 已成功上传到: {SERVER_COOKIE_PATH}")

                # 验证上传
                stdin, stdout, stderr = ssh.exec_command(f"ls -la {SERVER_COOKIE_PATH}")
                print(f"📋 服务器文件信息:")
                print(stdout.read().decode())

            finally:
                ssh.close()

            print("🎉 Cookie 保存和上传完成！")
            print("🤖 Bookbot 现在可以使用闲鱼 Cookie 自动回复消息")

            return True

        except Exception as e:
            print(f"❌ 保存 Cookie 失败: {e}")
            return False

        finally:
            print("🔄 正在关闭浏览器...")
            await browser.close()

async def main():
    """主函数"""

    print("=" * 60)
    print("  闲鱼 Cookie 本地保存工具")
    print("=" * 60)
    print()

    # 检查依赖
    try:
        import paramiko
    except ImportError:
        print("❌ 缺少 paramiko 依赖，请安装:")
        print("pip install paramiko")
        return

    # 执行保存和上传
    success = await save_and_upload_cookie()

    if success:
        print()
        print("=" * 60)
        print("  🎉 Cookie 配置完成！")
        print("=" * 60)
        print()
        print("📋 服务器 Cookie 文件:", SERVER_COOKIE_PATH)
        print("🤖 Bookbot 现在可以使用闲鱼功能")
        print()
        print("🧪 测试 Cookie:")
        print("ssh root@101.132.104.233 'cd /opt/bookbot && python3 test_login.py'")
        print()
    else:
        print()
        print("❌ Cookie 配置失败，请重试")

if __name__ == "__main__":
    asyncio.run(main())