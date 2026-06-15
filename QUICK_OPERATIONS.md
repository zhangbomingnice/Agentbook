# 🚀 Bookbot 快速操作指南

## 📱 Mac 上的快捷操作

### 1. 连接 VNC 完成闲鱼登录
```bash
cd /Users/bomingzhang/Desktop/Bookbot
./vnc_connect.sh
```

**在 VNC 窗口中操作：**
1. 打开 Chromium 浏览器
2. 访问: https://www.goofish.com/
3. 扫码登录闲鱼
4. 登录完成后关闭浏览器

### 2. 检查服务状态
```bash
# 在 Mac 上测试远程服务
curl http://101.132.104.233:8080/health
```

### 3. 查看服务日志
需要 SSH 到服务器：
```bash
ssh root@101.132.104.233
cd /opt/bookbot
tail -f data/bookbot.log
```

## 🛠️ 服务器管理命令

在服务器上执行以下命令：

### 启动/停止/重启
```bash
cd /opt/bookbot

# 启动服务
./start_bookbot.sh

# 停止服务
pkill -f enterprise.py

# 重启服务
pkill -f enterprise.py && nohup python3 scripts/enterprise.py > data/bookbot.log 2>&1 &
```

### 查看状态
```bash
# 检查进程
ps aux | grep enterprise

# 查看日志
tail -f data/bookbot.log

# 健康检查
curl http://localhost:8080/health

# 监控指标
curl http://localhost:8080/metrics
```

## 🧪 测试功能

### 测试搜索
```bash
cd /opt/bookbot
python3 scripts/enterprise.py --test-search "三体"
```

### 测试 LLM 连接
```bash
cd /opt/bookbot
python3 scripts/enterprise.py --test-llm
```

## 📊 监控面板

访问以下地址监控服务状态：

- **健康检查**: http://101.132.104.233:8080/health
- **监控指标**: http://101.132.104.233:8080/metrics

## 🔧 故障排除

### 服务无法启动
```bash
# 检查端口占用
netstat -tlnp | grep 8080

# 查看错误日志
tail -50 data/bookbot.log | grep ERROR

# 检查 Python 环境
python3 --version
```

### LLM API 失败
```bash
# 检查 API Key 配置
cat .env | grep API_KEY

# 测试 API 连接
curl -H "Authorization: Bearer YOUR_API_KEY" https://api.deepseek.com/v1/models
```

### 闲鱼 Cookie 失效
1. 运行 VNC 连接脚本
2. 重新扫码登录
3. Cookie 会自动保存

## 🎯 日常操作流程

### 每日检查
1. 检查服务状态: `curl http://101.132.104.233:8080/health`
2. 查看日志: `tail -30 data/bookbot.log`
3. 检查闲鱼连接状态

### 每周维护
1. 检查 LLM API 使用量
2. 清理旧日志文件
3. 验证闲鱼 Cookie 有效性

### 问题处理
1. 服务异常 → 查看日志 → 重启服务
2. Cookie 失效 → VNC 重新登录
3. API 失败 → 检查 API Key 配置

## 📞 获取帮助

### 查看文档
```bash
cd /Users/bomingzhang/Desktop/Bookbot
cat README.md
cat FINAL_STATUS.md
```

### 紧急联系
- 查看日志获取详细信息
- 重启服务解决临时问题
- 检查网络连接状态

## 🎉 配置完成确认清单

- [x] LLM API Key 配置完成
- [x] 代码语法错误修复完成
- [x] Bookbot 服务启动成功
- [x] 健康检查接口可访问
- [ ] 闲鱼扫码登录完成
- [ ] 搜索功能测试通过

**完成以上所有步骤后，您的 Bookbot 就可以正式运行了！** 🚀