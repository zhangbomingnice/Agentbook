# 🎉 闲鱼 Cookie 配置完整指南

## 📱 最简单的解决方案

由于 VNC 环境配置复杂，我为您准备了最简单的解决方案：**在本地 Mac 上完成登录，然后自动上传到服务器**。

## 🚀 操作步骤（5分钟完成）

### 方法一：使用本地脚本（推荐）

1. **安装依赖**
```bash
pip install playwright paramiko
playwright install chromium
```

2. **运行 Cookie 保存脚本**
```bash
cd /Users/bomingzhang/Desktop/Bookbot
python3 local_cookie_saver.py
```

3. **在打开的浏览器中扫码登录**
   - 脚本会自动打开浏览器显示闲鱼登录页面
   - 用手机闲鱼 APP 扫描二维码
   - 登录成功后，按回车键继续
   - Cookie 会自动保存并上传到服务器

### 方法二：手动上传（备选）

如果方法一有问题，可以手动操作：

1. **在本地浏览器中登录闲鱼**
   - 打开 https://www.goofish.com/
   - 扫码登录
   - 打开浏览器开发者工具（F12）
   - 进入 Application > Cookies
   - 导出所有 Cookie 为 JSON 文件

2. **上传到服务器**
```bash
# 使用 scp 上传
scp /path/to/cookies.json root@101.132.104.233:/opt/bookbot/xianyu_cookies.json
```

## ✅ 验证配置

上传 Cookie 后，验证是否成功：

```bash
# SSH 到服务器
ssh root@101.132.104.233

# 测试 Cookie
cd /opt/bookbot
python3 test_login.py
```

期望输出：
```
Current URL: https://www.goofish.com/
Login Status: ✅ Logged in
```

## 🎯 完成后的功能

Cookie 配置完成后，Bookbot 将具备以下功能：

- ✅ 自动读取闲鱼消息
- ✅ 智能回复买家询问
- ✅ 自动发送 PDF 文件
- ✅ 动态定价功能
- ✅ 书籍搜索和推荐

## 📊 当前系统状态

### ✅ 已完成
- **LLM API 配置** - DeepSeek API Key 已设置
- **代码修复** - 语法错误已修复
- **服务启动** - Bookbot Enterprise 运行中
- **监控接口** - 健康检查可访问

### ⏳ 待完成
- **闲鱼登录** - 需要获取闲鱼 Cookie

## 🔧 故障排除

### 问题1：paramiko 安装失败
```bash
pip install --upgrade pip
pip install paramiko
```

### 问题2：Playwright 浏览器无法启动
```bash
playwright install chromium
```

### 问题3：Cookie 上传失败
```bash
# 手动上传
scp /tmp/xianyu_cookies.json root@101.132.104.233:/opt/bookbot/xianyu_cookies.json
```

## 🎉 完成确认

当您看到以下输出时，表示配置完全成功：

```
✅ Cookie 配置完成！
🤖 Bookbot 现在可以使用闲鱼功能
📊 监控地址: http://101.132.104.233:8080/health
```

---

**🎯 推荐使用方法一（本地脚本），最简单可靠！**