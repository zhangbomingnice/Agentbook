# 🔧 简化的闲鱼 Cookie 配置方案

由于环境限制，我为您准备了最简单的解决方案。

## 🎯 最简单的方法：手动获取 Cookie

### 步骤 1：获取闲鱼 Cookie

在您的本地浏览器中：

1. **打开闲鱼网站**
   - 访问: https://www.goofish.com/
   - 扫码登录

2. **获取 Cookie**
   - 按 F12 打开开发者工具
   - 进入 "Application" 标签
   - 左侧选择 "Cookies" > "https://www.goofish.com"
   - 复制所有 Cookie 值

### 步骤 2：创建 Cookie 文件

创建一个 JSON 格式的 Cookie 文件：

```json
[
  {
    "name": "_l_g_",
    "value": "your_value_here",
    "domain": ".goofish.com",
    "path": "/",
    "expires": 1735689600,
    "httpOnly": true,
    "secure": true,
    "sameSite": "None"
  }
]
```

### 步骤 3：上传到服务器

使用以下命令上传：

```bash
# 如果有 sshpass
sshpass -p "$BOOKBOT_SERVER_PASSWORD" scp xianyu_cookies.json root@101.132.104.233:/opt/bookbot/

# 或者使用 scp 手动输入密码
scp xianyu_cookies.json root@101.132.104.233:/opt/bookbot/
```

## 🚀 替代方案：使用服务器上的脚本

由于服务器没有图形界面，我创建了一个简化的流程：

### 在服务器上运行：

```bash
# 1. SSH 到服务器
ssh root@101.132.104.233

# 2. 进入目录
cd /opt/bookbot

# 3. 运行 Cookie 保存脚本
python3 save_xianyu_cookie.py
```

**注意**：这需要服务器有 X11 转发或显示环境。

## 🎯 推荐方案：使用已有的 save_cookie.py

项目中已经有一个保存 Cookie 的脚本：

```bash
# 在本地 Mac 上
cd /Users/bomingzhang/Desktop/Bookbot

# 查看现有的 Cookie 获取脚本
cat get_xianyu_cookie.py
cat get_cookie_and_upload.py
```

这些脚本可能已经提供了获取和上传 Cookie 的功能。

## 📋 快速操作指南

1. **查看现有脚本**
```bash
ls -la /Users/bomingzhang/Desktop/Bookbot/*cookie*.py
```

2. **选择合适的方法**
   - 如果有图形界面：使用本地浏览器登录
   - 如果有 SSH 访问：使用服务器脚本
   - 手动创建 Cookie 文件

3. **验证配置**
```bash
# 在服务器上测试
ssh root@101.132.104.233 'cd /opt/bookbot && python3 test_login.py'
```

## 🔧 获取帮助

如果遇到问题：

1. **检查服务器连接**
```bash
ping 101.132.104.233
```

2. **查看详细日志**
```bash
ssh root@101.132.104.233
cd /opt/bookbot
tail -f data/bookbot.log
```

3. **检查服务状态**
```bash
curl http://101.132.104.233:8080/health
```

---

**💡 最简单的方法：在本地浏览器登录闲鱼，然后手动创建和上传 Cookie 文件！**