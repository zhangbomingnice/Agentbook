#!/bin/bash
# 从本地 Mac 上传代码到服务器
# 用法: BOOKBOT_SERVER_PASSWORD='你的密码' bash scripts/deploy_to_server.sh

set -e

HOST="${BOOKBOT_SERVER_HOST:-101.132.104.233}"
USER="${BOOKBOT_SERVER_USER:-root}"
REMOTE="/opt/bookbot"

if [ -z "$BOOKBOT_SERVER_PASSWORD" ]; then
    echo "请先设置服务器密码:"
    echo "  export BOOKBOT_SERVER_PASSWORD='你的root密码'"
    echo ""
    echo "密码在阿里云控制台 → 重置密码 获取"
    exit 1
fi

# 检查 sshpass
if ! command -v sshpass &>/dev/null; then
    echo "安装 sshpass..."
    brew install hudochenkov/sshpass/sshpass 2>/dev/null || brew install esolitos/ipa/sshpass 2>/dev/null || {
        echo "请手动安装 sshpass 或使用: ssh root@$HOST 手动上传"
        exit 1
    }
fi

echo "📦 上传 Bookbot 到 $USER@$HOST:$REMOTE ..."

sshpass -p "$BOOKBOT_SERVER_PASSWORD" ssh -o StrictHostKeyChecking=no "$USER@$HOST" "mkdir -p $REMOTE"

# 上传核心文件（排除大文件和密钥）
sshpass -p "$BOOKBOT_SERVER_PASSWORD" rsync -avz \
    --exclude '.venv' --exclude '__pycache__' --exclude '.git' \
    --exclude 'data/downloads' --exclude '.DS_Store' \
    bookbot/ scripts/ requirements.txt .env.example \
    "$USER@$HOST:$REMOTE/"

# 上传 .env（含 API Key）
if [ -f .env ]; then
    sshpass -p "$BOOKBOT_SERVER_PASSWORD" scp -o StrictHostKeyChecking=no .env "$USER@$HOST:$REMOTE/.env"
fi

echo "✅ 上传完成"
echo ""
echo "下一步，SSH 登录服务器执行部署:"
echo "  ssh root@$HOST"
echo "  cd $REMOTE && bash scripts/setup_plan_a.sh"
