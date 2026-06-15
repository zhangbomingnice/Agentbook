#!/bin/bash
# Mac VNC 连接脚本 - 在 Mac 终端执行

echo "🖥️  连接到 Bookbot 服务器 VNC..."
echo ""

# 检查是否有已有的 SSH 隧道
if lsof -i :5901 > /dev/null 2>&1; then
    echo "⚠️  端口 5901 已被占用"
    echo "正在清理..."
    pkill -f "ssh.*5901.*101.132.104.233" || true
    sleep 2
fi

echo "🔗 创建 SSH 隧道..."
echo "请输入服务器密码："

# 创建 SSH 隧道（需要用户输入密码）
ssh -L 5901:localhost:5901 -N -f root@101.132.104.233

# 等待连接建立
sleep 3

# 检查隧道是否成功建立
if lsof -i :5901 > /dev/null 2>&1; then
    echo "✅ SSH 隧道建立成功"
    echo "🚀 正在打开 VNC 连接..."

    # 使用 Mac 内置屏幕共享打开 VNC
    open vnc://localhost:5901

    echo "✅ VNC 连接已启动"
    echo ""
    echo "💡 使用提示："
    echo "1. 在 VNC 窗口中打开浏览器"
    echo "2. 访问: https://www.goofish.com/"
    echo "3. 扫码登录闲鱼"
    echo "4. 登录完成后关闭浏览器"
    echo ""
    echo "🔌 断开连接:"
    echo "pkill -f 'ssh.*5901.*101.132.104.233'"
else
    echo "❌ SSH 隧道建立失败"
    echo "请检查："
    echo "1. 服务器地址是否正确: 101.132.104.233"
    echo "2. 网络连接是否正常"
    echo "3. SSH 密码是否正确"
    exit 1
fi