# 🔧 闲鱼登录解决方案

由于 VNC 环境中没有浏览器，我为您准备了两个解决方案：

## 方案一：使用 Playwright 自动保存 Cookie（推荐）

### 步骤：

1. **在服务器上运行 Cookie 保存脚本**

```bash
# SSH 连接到服务器
ssh root@101.132.104.233

# 进入 Bookbot 目录
cd /opt/bookbot

# 运行 Cookie 保存脚本
python3 save_xianyu_cookie.py
```

2. **在打开的浏览器窗口中扫码登录**

脚本会自动打开一个浏览器窗口，显示闲鱼登录页面：
- 用手机闲鱼 APP 扫描二维码
- 在手机上确认登录
- 登录完成后，Cookie 会自动保存

3. **验证 Cookie**

```bash
# 测试 Cookie 是否有效
python3 test_login.py
```

## 方案二：修复 VNC 环境（需要更多时间）

如果需要使用 VNC 环境，需要安装桌面环境：

```bash
# 在服务器上执行
apt update
apt install -y xfce4 chromium-browser
```

然后重新配置 VNC 启动文件。

## 🚀 快速开始（推荐）

**使用方案一更简单可靠：**

1. 上传保存脚本到服务器
2. 运行 `python3 save_xianyu_cookie.py`
3. 在浏览器窗口中扫码登录
4. Cookie 自动保存完成

## 📋 Cookie 文件位置

- **路径**: `/opt/bookbot/xianyu_cookies.json`
- **格式**: JSON 格式的 Cookie 数组
- **用途**: Bookbot 使用此 Cookie 自动登录闲鱼

## 🧪 测试 Cookie 有效性

```bash
cd /opt/bookbot
python3 test_login.py
```

输出示例：
```
Current URL: https://www.goofish.com/
Login Status: ✅ Logged in
```

## 🔧 故障排除

### 问题1：Playwright 未安装
```bash
cd /opt/bookbot
pip install playwright
playwright install chromium
```

### 问题2：浏览器无法启动
```bash
# 检查显示环境
echo $DISPLAY

# 设置显示环境
export DISPLAY=:1
```

### 问题3：Cookie 失效
```bash
# 删除旧 Cookie
rm xianyu_cookies.json

# 重新运行保存脚本
python3 save_xianyu_cookie.py
```

## 📱 闲鱼登录步骤

1. **打开手机闲鱼 APP**
2. **点击"我的" -> "设置" -> "账号与安全"**
3. **选择"登录其他设备"**
4. **扫描浏览器中的二维码**
5. **确认登录**

## ✅ 完成标志

当您看到以下输出时，表示配置成功：

```
✅ Cookie 已保存: 95 个
🤖 Bookbot 现在可以使用此 Cookie
```

## 🎯 下一步

Cookie 保存成功后：

1. **测试 Bookbot 功能**
```bash
cd /opt/bookbot
python3 scripts/enterprise.py --test-search "三体"
```

2. **检查服务状态**
```bash
curl http://localhost:8080/health
```

3. **查看日志**
```bash
tail -f data/bookbot.log
```

**💡 提示：Playwright 方案比 VNC 更可靠，因为它专门设计用于自动化浏览器操作！**