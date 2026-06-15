# 闲鱼机器人接入 Bookbot 教程

> 方案 A：个人闲鱼号 + WebSocket 机器人 + Bookbot 智能回复  
> 你的服务器：`101.132.104.233`

---

## 一、整体架构（先理解再操作）

```
买家在闲鱼发私信
        ↓
闲鱼服务器（WebSocket 长连接）
        ↓
┌─────────────────────────────┐
│  闲鱼机器人 (端口 8090)        │  ← 负责：收消息、发消息、管理后台
│  /opt/xianyu-auto-reply      │
└──────────────┬──────────────┘
               │ POST /xianyu/reply
               ↓
┌─────────────────────────────┐
│  Bookbot API (端口 8080)     │  ← 负责：理解意图、找书、生成回复
│  /opt/bookbot               │
└──────────────┬──────────────┘
               │ 返回回复文字
               ↓
闲鱼机器人自动发给买家
```

**分工：**
- **机器人** = 闲鱼账号的「手脚」（登录、收发消息）
- **Bookbot** = 「大脑」（LLM 理解 + 找书逻辑）

---

## 二、当前服务器状态（已部署）

| 服务 | 端口 | 路径 | 状态检查 |
|------|------|------|----------|
| Bookbot API | 8080 | `/opt/bookbot` | `curl http://127.0.0.1:8080/health` |
| 闲鱼机器人 | 8090 | `/opt/xianyu-auto-reply` | 浏览器打开管理页 |

两个服务已设为开机自启：
- `systemctl status bookbot-api`
- `systemctl status xianyu-bot`

---

## 三、接入步骤（你要做的）

### 步骤 1：打开管理页面

管理页在服务器 **8090 端口**，外网默认访问不到，用 **SSH 隧道** 转发到本地。

**在 Mac 终端执行（窗口保持打开）：**

```bash
ssh -L 8090:127.0.0.1:8090 root@101.132.104.233
```

输入服务器 root 密码登录。

**浏览器打开：**

```
http://localhost:8090
```

看到登录/注册页面即成功。

---

### 步骤 2：注册管理员账号

> 这是**机器人后台**的账号，不是你的闲鱼号。

1. 打开 `http://localhost:8090/register.html`（或首页点「注册」）
2. 填写用户名、密码、邮箱（按页面要求）
3. 注册完成后登录

---

### 步骤 3：添加你的闲鱼卖家号

1. 登录后台 → 左侧菜单找到 **「账号管理」**
2. 点击 **「添加账号」** 或 **「添加闲鱼账号」**
3. 页面出现 **二维码**
4. 手机打开 **闲鱼 App** → 右上角扫一扫
5. 扫描电脑上的二维码
6. 在手机上确认登录
7. 后台显示 **「在线」** 或 **「连接成功」** 即完成

**注意：**
- 必须用你**卖书的闲鱼号**扫码
- 不要用个人买家小号
- Cookie 过期后需重新扫码（一般 7–30 天）

---

### 步骤 4：配置 Bookbot 回调（核心接入点）

让机器人在收到买家消息时，自动问 Bookbot 怎么回复。

**方式 A：已在服务器配好（默认）**

服务器上 `/opt/xianyu-auto-reply/global_config.yml` 已设为：

```yaml
AUTO_REPLY:
  api:
    enabled: true
    url: http://127.0.0.1:8080/xianyu/reply
```

**方式 B：在 Web 后台确认**

1. 进入 **「自动回复」** 或 **「AI 回复」** 设置
2. 开启 **API 回复** / **外部接口回复**
3. 回调地址填：

```
http://127.0.0.1:8080/xianyu/reply
```

4. 保存

**回调数据格式（机器人 → Bookbot）：**

```json
{
  "send_user_id": "买家ID",
  "send_user_name": "买家昵称",
  "send_message": "有没有 C++ Primer",
  "chat_id": "会话ID"
}
```

**Bookbot 返回格式：**

```json
{
  "code": 200,
  "data": {
    "send_msg": "你好！我是电子书助手..."
  }
}
```

---

### 步骤 5：设置回复优先级

机器人有多种回复方式，建议优先级：

```
指定商品回复  >  关键词回复  >  API回复(Bookbot)  >  默认回复
```

在后台 **「自动回复」** 中：
- **开启** API 回复 / AI 回复
- **关闭**或降低纯关键词回复的优先级（避免和 Bookbot 冲突）
- 默认回复可设为简短兜底：`"稍等，正在为您查找..."`

---

### 步骤 6：测试是否接通

**6.1 测 Bookbot API（在服务器或 Mac 上）：**

```bash
ssh root@101.132.104.233
curl http://127.0.0.1:8080/health
# 应返回: {"status":"ok",...}

curl -X POST http://127.0.0.1:8080/xianyu/reply \
  -H "Content-Type: application/json" \
  -d '{"send_user_id":"test","send_user_name":"测试买家","send_message":"C++ Primer 第5版"}'
# 应返回 Bookbot 的自动回复文字
```

**6.2 测真实私信：**

1. 用**另一个闲鱼号**（或朋友号）
2. 找到你的卖家商品 → 点「聊一聊」
3. 发送：`你好，有没有 C++ Primer 第5版`
4. 应在几秒内收到 Bookbot 问候 + 找书回复

**6.3 在后台查看：**

- **消息记录** / **日志**：能看到收到的消息和发出的回复
- Bookbot token 统计：`curl http://127.0.0.1:8080/bookbot/tokens`

---

## 四、日常运维

### 查看服务状态

```bash
ssh root@101.132.104.233

systemctl status bookbot-api    # Bookbot
systemctl status xianyu-bot     # 闲鱼机器人

# 查看日志
journalctl -u bookbot-api -f
journalctl -u xianyu-bot -f
```

### 重启服务

```bash
systemctl restart bookbot-api
systemctl restart xianyu-bot
```

### 闲鱼 Cookie 过期（收不到消息了）

重新扫码：
1. `ssh -L 8090:127.0.0.1:8090 root@101.132.104.233`
2. 打开 `http://localhost:8090`
3. 账号管理 → 对应账号 → **重新登录** / 扫码

### 或在 Mac 本地更新 Cookie 上传

```bash
cd ~/Desktop/Bookbot
export BOOKBOT_SERVER_PASSWORD='你的密码'
python3 local_cookie_saver.py
```

---

## 五、常见问题

### Q1：浏览器打不开 localhost:8090

- 确认 SSH 隧道窗口**没有关闭**
- 确认命令是 `-L 8090:127.0.0.1:8090`（不是 9000）
- 服务器上检查：`systemctl status xianyu-bot`

### Q2：扫码后显示离线

- 等 1–2 分钟再刷新
- 重启机器人：`systemctl restart xianyu-bot`
- 查看日志：`journalctl -u xianyu-bot -n 50`

### Q3：收到消息但不自动回复

1. 检查 Bookbot：`curl http://127.0.0.1:8080/health`
2. 检查回调地址是否为 `http://127.0.0.1:8080/xianyu/reply`
3. 检查 `global_config.yml` 里 `api.enabled: true`
4. 查看 Bookbot 日志：`journalctl -u bookbot-api -f`

### Q4：回复很慢

- 首次调用 DeepSeek API 可能 3–5 秒，正常
- 检查服务器网络：`curl https://api.deepseek.com`

### Q5：想直接公网访问管理页（不用 SSH 隧道）

阿里云控制台 → 防火墙 → 添加规则 → 放行 **8090**  
然后访问：`http://101.132.104.233:8090`  
（有安全风险，建议仅测试时开放）

---

## 六、接口说明（给开发者）

Bookbot 提供两个 HTTP 接口：

| 接口 | 方法 | 用途 |
|------|------|------|
| `/xianyu/reply` | POST | 闲鱼机器人回调（标准格式） |
| `/bookbot/chat` | POST | 简化测试格式 |
| `/health` | GET | 健康检查 |
| `/bookbot/tokens` | GET | LLM token 消耗统计 |

**本地测试 Bookbot（不需要闲鱼）：**

```bash
python3 scripts/sales_daemon.py --test "C++ Primer 第5版"
python3 scripts/test_llm.py
```

---

## 七、下一步优化

- [ ] 扫码登录成功后，用另一个号实测完整对话流程
- [ ] 配置阿里云防火墙放行 8080（如需外网测 API）
- [ ] 书单 AI 填充后，替换 Stub 检索为本地图书馆
- [ ] 接入 Qwen-VL 识图（买家发书籍截图时）

---

## 快速命令备忘

```bash
# 1. 打开管理页
ssh -L 8090:127.0.0.1:8090 root@101.132.104.233

# 2. 浏览器
open http://localhost:8090

# 3. 检查服务
ssh root@101.132.104.233 "systemctl is-active bookbot-api xianyu-bot"

# 4. 测试 Bookbot
ssh root@101.132.104.233 'curl -s http://127.0.0.1:8080/health'
```
