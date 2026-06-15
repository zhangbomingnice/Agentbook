#!/usr/bin/env python3
"""
Xianyu cookie helper - extract cookies from browser for authentication.
Run this manually in your browser to export cookies.
"""


def get_cookies_instructions():
    print("""
=== 获取闲鱼 Cookie 的步骤 ===

方法一：浏览器 DevTools (推荐)
1. 打开 Chrome，登录 https://www.goofish.com
2. 按 F12 打开 DevTools
3. 切换到 Application → Cookies → https://www.goofish.com
4. 复制所有 cookie 的 name=value 对，或者右键 → Export as JSON
5. 粘贴到 ~/.bookbot_cookies 文件

方法二：Console 导出
1. 登录后按 F12 → Console
2. 运行: document.cookie
3. 复制输出的 cookie 字符串

方法三：Export cookies 插件
1. 安装 "EditThisCookie" 或 "Cookie-Editor" 插件
2. 点击插件 → Export → JSON
3. 保存到 ~/.bookbot_cookies

拿到 cookie 后设置环境变量:
  export BOOKBOT_XIANYU_COOKIE='你的cookieJSON字符串'

或者放在项目 .env 文件中。
""")


if __name__ == "__main__":
    get_cookies_instructions()
