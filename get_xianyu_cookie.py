#!/usr/bin/env python3
"""
闲鱼登录助手 - 自动获取 cookie
Usage: python3 get_xianyu_cookie.py
"""

import json
import os

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("正在安装 playwright...")
    os.system("pip3 install playwright")
    os.system("playwright install chromium")
    from playwright.sync_api import sync_playwright

def main():
    print("=" * 60)
    print("  闲鱼 Cookie 获取工具")
    print("=" * 60)
    print()
    print("1. 浏览器即将打开，请扫码登录闲鱼")
    print("2. 登录成功后，回到终端按回车")
    print()
    input("按回车开始...")
    print()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        page = context.new_page()

        print("正在打开闲鱼...")
        page.goto("https://www.goofish.com")
        print("浏览器已打开，请扫码登录")
        print()

        input("登录完成后按回车...")
        print()

        # 验证登录状态
        page.goto("https://www.goofish.com/message")
        page.wait_for_timeout(3000)

        # 保存 cookie
        cookies = context.cookies()
        output_file = "xianyu_cookies.json"
        with open(output_file, "w") as f:
            json.dump(cookies, f, indent=2)

        print(f"✅ Cookie 已保存到: {os.path.abspath(output_file)}")
        print(f"   共 {len(cookies)} 条 cookie")
        print()

        # 截图确认
        page.screenshot(path="xianyu_logged_in.png")
        print("📸 截图已保存: xianyu_logged_in.png")
        print()
        print("下一步:")
        print("  scp xianyu_cookies.json root@101.132.104.233:/opt/bookbot/")
        print()

        browser.close()

if __name__ == "__main__":
    main()
