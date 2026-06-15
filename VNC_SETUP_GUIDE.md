# 🖥️ Mac VNC 连接完整指南

## 📋 前提条件检查

### 1. 检查服务器 VNC 状态
```bash
# SSH 连接到服务器
ssh root@101.132.104.233

# 检查 VNC 是否运行
pgrep -f Xtigervnc

# 如果没有运行，启动 VNC
vncserver :1 -geometry 1280x800 -depth 24

# 设置 VNC 密码（如果是第一次）
vncpasswd
```

### 2. 获取 VNC 连接信息
```bash
# 查看VNC端口
netstat -tlnp | grep 590

# 查看VNC进程
ps aux | grep vnc
```

## 🚀 Mac VNC 连接方法

### 方法一：内置屏幕共享（最简单）

#### Step 1: 创建 SSH 隧道
```bash
# 在 Mac 终端执行
ssh -L 5901:localhost:5901 -N -f root@101.132.104.233

# 参数说明：
# -L 5901:localhost:5901  # 本地端口转发
# -N                     # 不执行远程命令
# -f                     # 后台运行
```

#### Step 2: 连接 VNC
```bash
# 方法 A：使用 open 命令
open vnc://localhost:5901

# 方法 B：使用 Finder
# 1. 打开 Finder
# 2. 点击 "前往" -> "连接服务器"
# 3. 输入: vnc://localhost:5901
# 4. 点击连接

# 方法 C：使用 Cmd+K 快捷键
# 1. 在 Finder 中按 Cmd+K
# 2. 输入: vnc://localhost:5901
# 3. 点击连接
```

### 方法二：使用第三方 VNC 客户端

#### 安装 RealVNC Viewer
```bash
# 使用 Homebrew 安装
brew install --cask realvnc-vnc-viewer

# 或者直接下载
# 访问: https://www.realvnc.com/en/connect/download/viewer/
```

#### 连接步骤
1. 打开 VNC Viewer
2. 点击 "File" -> "New connection"
3. 输入: `localhost:5901`
4. 点击 "OK"
5. 输入 VNC 密码（如果设置了）

### 方法三：使用 Chicken of the VNC（免费）
```bash
# 安装
brew install --cask chicken

# 连接步骤
1. 打开 Chicken of the VNC
2. 点击 "Connection" -> "New"
3. 输入:
   - Host: localhost
   - Port: 5901
4. 点击 "Connect"
```

## 🔧 故障排除

### 问题1：SSH 隧道连接失败
```bash
# 检查SSH连接
ssh -v root@101.132.104.233

# 检查本地端口是否被占用
lsof -i :5901

# 如果端口被占用，使用其他端口
ssh -L 5902:localhost:5901 -N -f root@101.132.104.233
# 然后连接 vnc://localhost:5902
```

### 问题2：VNC 连接超时
```bash
# 检查服务器VNC服务
ssh root@101.132.104.233 "netstat -tlnp | grep 590"

# 重启VNC服务
ssh root@101.132.104.233 "vncserver -kill :1 && vncserver :1"

# 检查防火墙
ssh root@101.132.104.233 "iptables -L -n | grep 590"
```

### 问题3：VNC 密码错误
```bash
# 在服务器上重置VNC密码
ssh root@101.132.104.233
vncpasswd
# 按提示设置新密码

# 重启VNC服务
vncserver -kill :1
vncserver :1
```

### 问题4：屏幕显示问题
```bash
# 调整VNC分辨率
ssh root@101.132.104.233
vncserver -kill :1
vncserver :1 -geometry 1280x800 -depth 24
```

## 📱 VNC 连接后的闲鱼登录步骤

### 1. 打开浏览器
在 VNC 桌面环境中：
1. 点击 Applications 菜单
2. 打开 Chromium 或 Firefox
3. 访问: https://www.goofish.com/

### 2. 扫码登录
1. 点击 "扫码登录"
2. 使用手机闲鱼 APP 扫描二维码
3. 在手机上确认登录

### 3. 验证登录
1. 检查是否显示用户头像
2. 确认可以访问消息页面
3. 关闭浏览器（Cookie 会自动保存）

### 4. 保存 Cookie（如果需要手动）
```bash
# 在服务器上，Cookie 会自动保存到：
/opt/bookbot/xianyu_cookies.json

# 检查 Cookie 文件
ls -la /opt/bookbot/xianyu_cookies.json
cat /opt/bookbot/xianyu_cookies.json
```

## 🎯 验证连接成功

连接成功后，您应该能够：
- ✅ 看到远程桌面
- ✅ 使用鼠标和键盘控制
- ✅ 打开浏览器访问网站
- ✅ 完成闲鱼登录

## 🚀 下一步

完成闲鱼登录后：
```bash
# 1. 断开 VNC 连接（关闭窗口即可）
# 2. SSH 隧道会自动断开
# 3. 启动 Bookbot 服务
ssh root@101.132.104.233
cd /opt/bookbot
python3 scripts/start.py
```

## 💡 使用技巧

### 自动化 SSH 隧道
```bash
# 创建快捷脚本
cat <<'EOF'> ~/connect-bookbot-vnc.sh
#!/bin/bash
echo "正在连接到 Bookbot VNC..."
ssh -L 5901:localhost:5901 -N -f root@101.132.104.233
echo "SSH 隧道已建立，连接 VNC://localhost:5901"
sleep 2
open vnc://localhost:5901
EOF

chmod +x ~/connect-bookbot-vnc.sh

# 使用时直接运行
./connect-bookbot-vnc.sh
```

### 断开所有连接
```bash
# 关闭 VNC 连接（关闭窗口）
# 停止 SSH 隧道
pkill -f "ssh.*5901.*101.132.104.233"

# 或者找到进程并杀掉
ps aux | grep "ssh.*5901"
kill <PID>
```

## 📞 获取帮助

如果遇到问题：
1. 检查网络连接
2. 验证服务器地址
3. 查看 VNC 日志
4. 重新启动 VNC 服务

**现在您就可以开始配置 VNC 连接了！** 🎉
