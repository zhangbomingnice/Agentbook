#!/bin/bash
# 方案 A：Docker 部署闲鱼机器人 + systemd 部署 Bookbot
set -e

BOOKBOT_DIR="/opt/bookbot"
XIANYU_DIR="/opt/xianyu-auto-reply"

echo "=========================================="
echo "  方案 A 部署 - $(date)"
echo "=========================================="

# swap（2G 内存必备）
if [ ! -f /swapfile ]; then
    fallocate -l 2G /swapfile && chmod 600 /swapfile
    mkswap /swapfile && swapon /swapfile
    grep -q swapfile /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

apt-get update -qq
apt-get install -y -qq python3 python3-pip python3-venv git curl docker.io docker-compose 2>/dev/null || true
systemctl enable docker && systemctl start docker

# ── Bookbot Reply API ──
cd "$BOOKBOT_DIR"
python3 -m venv venv
source venv/bin/activate
pip install -q -r requirements.txt

cat > /etc/systemd/system/bookbot-api.service << 'EOF'
[Unit]
Description=Bookbot Reply API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/bookbot
EnvironmentFile=/opt/bookbot/.env
ExecStart=/opt/bookbot/venv/bin/python /opt/bookbot/scripts/reply_api.py --port 8080
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable bookbot-api
systemctl restart bookbot-api

# ── 闲鱼机器人 (Docker) ──
if [ ! -d "$XIANYU_DIR" ]; then
    git clone --depth 1 https://github.com/GuDong2003/xianyu-auto-reply-fix.git "$XIANYU_DIR"
fi
cd "$XIANYU_DIR"
chmod +x docker-deploy.sh 2>/dev/null || true
if [ -f docker-deploy.sh ]; then
    ./docker-deploy.sh
else
    docker compose up -d --build 2>/dev/null || docker-compose up -d --build
fi

sleep 5
echo ""
echo "=========================================="
echo "  部署结果"
echo "=========================================="
curl -s http://127.0.0.1:8080/health && echo " ← Bookbot API OK" || echo "Bookbot API 启动失败，运行: journalctl -u bookbot-api -f"
curl -s http://127.0.0.1:9000/health && echo " ← 闲鱼机器人 OK" || echo "闲鱼机器人启动中，稍等 1 分钟再试"

echo ""
echo "下一步（在你 Mac 上执行）:"
echo "  ssh -L 9000:127.0.0.1:9000 root@101.132.104.233"
echo "  浏览器打开 http://localhost:9000"
echo "  → 注册 → 添加闲鱼账号 → 闲鱼App扫码"
echo "  → AI回复里填: http://127.0.0.1:8080/xianyu/reply"
echo ""
