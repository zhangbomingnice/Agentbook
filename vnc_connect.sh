#!/bin/bash
# Mac 上的 VNC 连接快捷脚本

echo "🖥️  连接到 Bookbot 服务器 VNC..."
echo ""

# 清理旧连接
echo "清理旧连接..."
pkill -f "ssh.*5901.*101.132.104.233" 2>/dev/null || true
sleep 1

# 创建 SSH 隧道
echo "创建 SSH 隧道..."
expect << 'EXPECT_EOF'
set timeout 30
spawn ssh -L 5901:localhost:5901 -N -f root@101.132.104.233
expect {
    "password:" {
        send "$env(BOOKBOT_SERVER_PASSWORD)\r"
        exp_continue
    }
    "Password:" {
        send "$env(BOOKBOT_SERVER_PASSWORD)\r"
        exp_continue
    }
    timeout {
        puts "SSH 隧道已建立"
    }
}
EXPECT_EOF

# 等待连接建立
sleep 3

# 检查隧道是否成功
if lsof -i :5901 > /dev/null 2>&1; then
    echo "✅ SSH 隧道建立成功"
    echo "🚀 打开 VNC 连接..."

    # 打开 VNC
    open vnc://localhost:5901

    echo "✅ VNC 连接已启动"
    echo ""
    echo "📱 在 VNC 窗口中:"
    echo "1. 打开 Chromium 浏览器"
    echo "2. 访问: https://www.goofish.com/"
    echo "3. 扫码登录闲鱼"
    echo "4. 登录完成后关闭浏览器"
    echo ""
    echo "💡 登录完成后，Cookie 会自动保存到服务器"
    echo "🔌 断开连接: pkill -f 'ssh.*5901.*101.132.104.233'"
else
    echo "❌ SSH 隧道建立失败"
    echo "请检查网络连接和服务器状态"
    exit 1
fi