#!/usr/bin/env python3
"""远程部署 Bookbot 到服务器（paramiko + rsync via tar）."""
import os
import sys
import tarfile
import io
import time

try:
    import paramiko
except ImportError:
    print("pip install paramiko")
    sys.exit(1)

HOST = os.getenv("BOOKBOT_SERVER_HOST", "101.132.104.233")
USER = os.getenv("BOOKBOT_SERVER_USER", "root")
PASSWORD = os.getenv("BOOKBOT_SERVER_PASSWORD", "")
REMOTE = "/opt/bookbot"
PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INCLUDE = ["bookbot", "scripts", "requirements.txt", ".env", ".env.example"]
EXCLUDE_DIRS = {"__pycache__", ".venv", ".git", "data/downloads"}


def make_tarball() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for item in INCLUDE:
            path = os.path.join(PROJECT, item)
            if os.path.exists(path):
                tar.add(path, arcname=item)
    buf.seek(0)
    return buf.read()


def run_ssh(cmd: str, timeout=600) -> tuple[int, str, str]:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASSWORD, timeout=15)
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode()
    err = stderr.read().decode()
    code = stdout.channel.recv_exit_status()
    client.close()
    return code, out, err


def upload_and_deploy():
    if not PASSWORD:
        print("❌ 设置 BOOKBOT_SERVER_PASSWORD")
        sys.exit(1)

    print(f"📦 打包上传到 {HOST}:{REMOTE} ...")
    data = make_tarball()
    print(f"   包大小: {len(data)/1024:.0f} KB")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASSWORD, timeout=15)

    client.exec_command(f"mkdir -p {REMOTE}")
    sftp = client.open_sftp()
    remote_tar = f"{REMOTE}/bookbot_deploy.tar.gz"
    with sftp.file(remote_tar, "wb") as f:
        f.write(data)
    sftp.close()

    cmd = f"""
cd {REMOTE}
tar -xzf bookbot_deploy.tar.gz
rm -f bookbot_deploy.tar.gz
chmod +x scripts/setup_plan_a.sh
bash scripts/setup_plan_a.sh
"""
    print("🚀 执行远程部署...")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=900)
    out = stdout.read().decode()
    err = stderr.read().decode()
    code = stdout.channel.recv_exit_status()
    client.close()

    print(out)
    if err:
        print("STDERR:", err)
    print(f"退出码: {code}")
    return code == 0


def check_health():
    print("\n🔍 健康检查...")
    for port, name in [(8080, "Bookbot API"), (9000, "闲鱼机器人")]:
        code, out, err = run_ssh(f"curl -s --connect-timeout 5 http://127.0.0.1:{port}/health || echo FAIL")
        status = "✅" if "ok" in out.lower() or "healthy" in out.lower() else "⏳"
        print(f"  {status} {name} (:{port}): {out.strip()[:80]}")


if __name__ == "__main__":
    ok = upload_and_deploy()
    if ok:
        time.sleep(3)
        check_health()
        print("\n✅ 部署完成！下一步：")
        print("  ssh -L 9000:127.0.0.1:9000 root@101.132.104.233")
        print("  浏览器 http://localhost:9000 → 扫码登录闲鱼")
    else:
        sys.exit(1)
