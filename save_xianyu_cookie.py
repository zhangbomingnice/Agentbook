#!/usr/bin/env python3
"""
使用 Playwright 自动保存闲鱼 Cookie
无需 VNC 环境，直接在命令行中完成登录
"""

import asyncio
import json
import os
import sys
from playwright.async_api import async_playwright

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

async def save_xianyu_cookie():
    """使用 Playwright 自动化保存闲鱼 Cookie"""

    print("🚀 启动浏览器进行闲鱼登录...")

    async with async_playwright() as p:
        # 启动 Chromium 浏览器（非无头模式，需要手动扫码）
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
            print("🔍 登录完成后，按 Ctrl+C 或关闭浏览器窗口继续")

            # 等待用户登录（检测登录成功的标志）
            await page.wait_for_timeout(5000)

            # 检查是否登录成功（检测用户头像或消息元素）
            try:
                # 等待用户登录 - 最多等待5分钟
                for i in range(60):
                    await page.wait_for_timeout(5000)

                    # 检查是否登录成功
                    if await page.locator('[class*="avatar"], [class*="user"], [class*="profile"]').count() > 0:
                        print("✅ 检测到登录成功！")
                        break

                    if "login" not in page.url.lower():
                        print("✅ 检测到页面跳转，可能已登录")
                        break

                    print(f"⏳ 等待登录中... ({i+1}/60)")
                    if i == 59:
                        print("⚠️  超时，请检查是否已登录")
                        return False

            except Exception as e:
                print(f"⚠️  登录检测: {e}")

            print("🍪 正在保存 Cookie...")

            # 保存所有 Cookie
            cookies = await context.cookies()

            # 保存到文件
            cookie_file = "/opt/bookbot/xianyu_cookies.json"
            with open(cookie_file, "w") as f:
                json.dump(cookies, f, indent=2)

            print(f"✅ Cookie 已保存到: {cookie_file}")
            print(f"📊 共保存 {len(cookies)} 个 Cookie")

            # 显示部分 Cookie 信息（不显示完整值）
            print("\n📋 Cookie 预览:")
            for cookie in cookies[:5]:
                print(f"  - {cookie['name']}: {cookie['value'][:20]}...")

            print(f"\n  还有 {len(cookies) - 5} 个 Cookie...")

            # 验证 Cookie 文件
            print("\n🔍 验证 Cookie 文件...")
            if os.path.exists(cookie_file):
                with open(cookie_file) as f:
                    saved_cookies = json.load(f)
                print(f"✅ Cookie 文件验证成功，共 {len(saved_cookies)} 个 Cookie")
                return True
            else:
                print("❌ Cookie 文件保存失败")
                return False

        except Exception as e:
            print(f"❌ 保存 Cookie 失败: {e}")
            return False

        finally:
            print("🔄 正在关闭浏览器...")
            await browser.close()

async def test_cookie_with_browser():
    """使用浏览器测试 Cookie 有效性"""

    cookie_file = "/opt/bookbot/xianyu_cookies.json"

    if not os.path.exists(cookie_file):
        print("❌ Cookie 文件不存在，请先登录")
        return False

    print("🧪 测试 Cookie 有效性...")

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()

            # 加载 Cookie
            with open(cookie_file) as f:
                cookies = json.load(f)

            await context.add_cookies(cookies)

            page = await context.new_page()
            await page.goto("https://www.goofish.com/", wait_until="networkidle", timeout=30000)

            # 检查是否仍然登录
            current_url = page.url
            is_logged_in = "login" not in current_url.lower()

            print(f"📊 当前 URL: {current_url}")
            print(f"📊 登录状态: {'✅ 已登录' if is_logged_in else '❌ 未登录'}")

            await browser.close()

            return is_logged_in

    except Exception as e:
        print(f"❌ 测试 Cookie 失败: {e}")
        return False

async def main():
    """主函数"""

    print("=" * 60)
    print("  闲鱼 Cookie 自动保存工具")
    print("=" * 60)
    print()

    # 检查是否已有 Cookie
    if os.path.exists("/opt/bookbot/xianyu_cookies.json"):
        print("📁 发现已存在的 Cookie 文件")
        print("选择操作:")
        print("1. 测试现有 Cookie 有效性")
        print("2. 重新登录获取新 Cookie")

        choice = input("请选择 (1/2): ").strip()

        if choice == "1":
            success = await test_cookie_with_browser()
            if success:
                print("✅ Cookie 有效，无需重新登录")
                return
            else:
                print("❌ Cookie 已失效，需要重新登录")
                print()
        elif choice == "2":
            print("🔄 开始重新登录...")
            print()
        else:
            print("❌ 无效选择")
            return

    # 保存 Cookie
    success = await save_xianyu_cookie()

    if success:
        print()
        print("=" * 60)
        print("  🎉 Cookie 保存成功！")
        print("=" * 60)
        print()
        print("📋 Cookie 文件: /opt/bookbot/xianyu_cookies.json")
        print("🤖 Bookbot 现在可以使用此 Cookie 自动回复消息")
        print()
        print("🧪 测试 Cookie:")
        print("  python3 save_xianyu_cookie.py")
        print()
        print("🔄 重新获取 Cookie:")
        print("  删除 xianyu_cookies.json 后重新运行此脚本")
        print()
    else:
        print()
        print("❌ Cookie 保存失败，请重试")

if __name__ == "__main__":
    asyncio.run(main())