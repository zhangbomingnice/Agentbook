# 🚀 Bookbot 快速启动指南

## 📋 当前状态

✅ **已完成:**
- 代码部署到服务器 (101.132.104.233)
- Python 环境和依赖安装
- VNC 远程桌面配置
- 所有核心模块开发完成

⏳ **待完成 (2 分钟):**
1. 配置 LLM API Key
2. VNC 扫码登录闲鱼
3. 启动服务

## 🔧 配置步骤

### 第一步：配置 LLM API Key (1 分钟)

```bash
# SSH 连接到服务器
ssh root@101.132.104.233

# 编辑环境变量文件
nano /opt/bookbot/.env

# 填入以下信息 (推荐使用 StepFun):
LLM_PROVIDER=stepfun
LLM_API_KEY=your_stepfun_api_key_here
LLM_MODEL=step-1-8k
LLM_API_BASE=https://api.stepfun.com/v1
```

**获取 StepFun API Key:**
1. 访问: https://api.stepfun.com/
2. 注册账号并获取 API Key
3. 价格: ¥0.005/1K tokens (性价比很高)

**备选方案:**
- **DeepSeek:** ¥0.001/1K tokens (更便宜)
- **OpenAI:** $0.005/1K tokens (效果最佳)

### 第二步：VNC 扫码登录闲鱼 (1 分钟)

```bash
# 在 Mac 终端设置 SSH 隧道
ssh -L 5901:localhost:5901 root@101.132.104.233

# 打开 Mac 屏幕共享
# 点击 "前往" -> "连接服务器"
# 输入: vnc://localhost:5901
```

**在 VNC 窗口中:**
1. 打开 Chromium 浏览器
2. 访问: https://www.goofish.com/
3. 扫码登录闲鱼账号
4. 登录成功后关闭浏览器

### 第三步：启动服务 (30 秒)

```bash
# 在服务器上执行
cd /opt/bookbot
python3 scripts/start.py

# 检查状态
python3 scripts/start.py --status

# 查看日志
python3 scripts/start.py --logs
```

## 🎯 验证安装

### 测试 LLM 连接
```bash
cd /opt/bookbot
python3 scripts/enterprise.py --test-llm
```

### 测试搜索功能
```bash
python3 scripts/enterprise.py --test-search "C++ Primer"
```

### 检查健康状态
```bash
curl http://101.132.104.233:8080/health
curl http://101.132.104.233:8080/metrics
```

## 📊 监控和维护

### 实时监控
```bash
# 查看实时日志
tail -f /opt/bookbot/data/bookbot.log

# 检查进程状态
ps aux | grep bookbot

# 查看系统资源
htop
```

### 重启服务
```bash
cd /opt/bookbot
python3 scripts/start.py --stop
python3 scripts/start.py
```

## 🛠️ 常见问题解决

### LLM API 连接失败
```bash
# 检查 API Key
cat /opt/bookbot/.env | grep API_KEY

# 测试网络连接
curl -I https://api.stepfun.com/v1

# 查看详细日志
tail -50 /opt/bookbot/data/bookbot.log
```

### 闲鱼 Cookie 失效
```bash
# 检查 Cookie 文件
ls -la /opt/bookbot/xianyu_cookies.json

# 重新登录
# 通过 VNC 连接，重新扫码登录
```

### VNC 连接问题
```bash
# 检查 VNC 服务
pgrep -f Xtigervnc

# 重启 VNC
vncserver :1
```

## 🎉 启动成功标志

当您看到以下输出时，说明启动成功：

```
✅ Environment file found
✅ Xianyu cookie found
✅ Bookbot started!
   PID: 12345
   Log: /opt/bookbot/data/bookbot.log

📊 Monitor: http://101.132.104.233:8080/health
```

## 📞 技术支持

如遇到问题，可以：
1. 查看日志文件: `/opt/bookbot/data/bookbot.log`
2. 检查配置文件: `/opt/bookbot/.env`
3. 运行测试: `python3 scripts/enterprise.py --test-llm`

## 🚀 下一步

启动成功后，您可以：
1. 📱 通过闲鱼接收买家消息
2. 🔍 自动搜索和回复
3. 💰 智能定价和收款
4. 📊 查看业务数据

**开始您的自动售书之旅吧！** 🎉
