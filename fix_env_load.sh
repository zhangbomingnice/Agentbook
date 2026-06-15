#!/bin/bash
# 修复 .env 加载并重启服务

echo "🔧 修复 .env 加载..."

# 确保 LLMClient 能正确读取 .env
cat > /tmp/test_env.py << 'PYTHON'
import os
import sys
sys.path.insert(0, '/opt/bookbot')

# 测试直接加载
from dotenv import load_dotenv
load_dotenv('/opt/bookbot/.env')
api_key = os.getenv('LLM_API_KEY')
print(f"API Key 状态: {'✅ 已配置' if api_key else '❌ 未配置'}")

# 测试 LLMClient
from bookbot.enterprise.llm_client import LLMClient
client = LLMClient()
print(f"LLMClient API Key: {'✅ 已配置' if client.api_key else '❌ 未配置'}")
PYTHON

cd /opt/bookbot
python3 /tmp/test_env.py

# 重启服务
echo "🔄 重启服务..."
pkill -f enterprise.py
sleep 2
nohup python3 scripts/enterprise.py > data/bookbot.log 2>&1 &
sleep 3

echo "📊 新的日志状态..."
tail -10 data/bookbot.log

echo "🧪 测试健康检查..."
curl -s http://localhost:8080/health

echo ""
echo "✅ 修复完成！"