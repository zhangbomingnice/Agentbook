#!/bin/bash
# Bookbot 自动配置脚本
# 在已连接到服务器的终端中执行此脚本

set -e

echo "🚀 开始配置 Bookbot..."
echo ""

# 检查是否在正确的服务器上
echo "📍 检查服务器环境..."
if [ ! -d "/opt/bookbot" ]; then
    echo "❌ 错误：未找到 /opt/bookbot 目录"
    echo "请确保您已连接到正确的服务器 101.132.104.233"
    exit 1
fi

echo "✅ 服务器环境检查通过"
echo ""

# Step 1: 配置 LLM API Key
echo "🔑 步骤 1/4：配置 LLM API Key"
echo "请提供您的 DeepSeek API Key："
read -s API_KEY
echo ""

if [ -z "$API_KEY" ]; then
    echo "❌ API Key 不能为空"
    exit 1
fi

# 创建 .env 文件
cat > /opt/bookbot/.env << EOF
# Bookbot Configuration

# === LLM ===
LLM_PROVIDER=deepseek
LLM_API_KEY=$API_KEY
LLM_MODEL=deepseek-chat
LLM_API_BASE=https://api.deepseek.com/v1
LLM_TIMEOUT=30

# === Memory ===
BOOKBOT_MEMORY_DB=data/memory.db
BOOKBOT_SESSION_DB=data/sessions.db
BOOKBOT_BOOK_INDEX=data/books.db

# === Downloads ===
BOOKBOT_DOWNLOAD_DIR=data/downloads

# === Xianyu ===
XIANYU_COOKIE=
XIANYU_POLL_INTERVAL=30

# === Alerting ===
ALERT_WEBHOOK_URL=

# === Logging ===
LOG_LEVEL=INFO
EOF

echo "✅ LLM API Key 配置完成"
echo ""

# Step 2: 设置 VNC 环境
echo "🖥️  步骤 2/4：检查 VNC 环境"
if pgrep -f Xtigervnc > /dev/null; then
    echo "✅ VNC 服务已运行"
else
    echo "🔄 启动 VNC 服务..."
    vncserver :1 -geometry 1280x800 -depth 24
    echo "✅ VNC 服务已启动"
fi

# 检查 Cookie 文件
if [ -f "/opt/bookbot/xianyu_cookies.json" ]; then
    echo "✅ 闲鱼 Cookie 文件已存在"
else
    echo "⚠️  闲鱼 Cookie 文件不存在，需要登录"
fi

echo ""

# Step 3: 测试 LLM 连接
echo "🧪 步骤 3/4：测试 LLM 连接"
cd /opt/bookbot
python3 -c "
import sys
sys.path.insert(0, '/opt/bookbot')
from bookbot.enterprise.llm_client import LLMClient
import os

client = LLMClient()
if client.api_key:
    print('✅ LLM API Key 配置正确')
    print('📡 测试连接中...')
    try:
        result = client.parse_intent('我要找《三体》这本书')
        print('✅ LLM 连接测试成功')
        print(f'📊 解析结果: {result}')
    except Exception as e:
        print(f'⚠️  LLM 连接测试失败: {e}')
else:
    print('❌ LLM API Key 配置错误')
    sys.exit(1)
" || echo "⚠️  LLM 测试跳过"

echo ""

# Step 4: 启动 Bookbot 服务
echo "🚀 步骤 4/4：启动 Bookbot 服务"
echo "是否现在启动 Bookbot 服务？(y/n)"
read -s confirm
echo ""

if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
    echo "🔄 正在启动服务..."
    python3 scripts/start.py
else
    echo "⏸️  服务启动已跳过"
    echo "稍后可以运行: python3 scripts/start.py"
fi

echo ""
echo "🎉 配置完成！"
echo ""
echo "📋 后续步骤："
echo "1. VNC 连接（如需要登录闲鱼）"
echo "2. 检查服务状态: python3 scripts/start.py --status"
echo "3. 查看日志: python3 scripts/start.py --logs"
echo ""
echo "📊 监控地址: http://101.132.104.233:8080/health"