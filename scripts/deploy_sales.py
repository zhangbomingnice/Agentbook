#!/usr/bin/env python3
"""部署 Bookbot 到远程服务器."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEPLOY_FILES = [
    "bookbot/",
    "scripts/",
    "requirements.txt",
    ".env.example",
]

REMOTE_DIR = "/opt/bookbot"
SERVICE_NAME = "bookbot"


def run(cmd: list[str], check=True) -> subprocess.CompletedProcess:
    print(f"  $ {' '.join(cmd)}")
    return subprocess.run(cmd, check=check, capture_output=True, text=True)


def deploy(host: str, user: str = "root"):
    """rsync 代码到服务器并重启服务."""
    target = f"{user}@{host}:{REMOTE_DIR}/"

    print(f"📦 Deploying to {target}")

    for item in DEPLOY_FILES:
        src = PROJECT_ROOT / item
        if not src.exists():
            continue
        run(["rsync", "-avz", "--delete", str(src), target])

    # 远程安装依赖 + 重启
    remote_cmds = f"""
cd {REMOTE_DIR}
pip3 install -r requirements.txt -q
playwright install chromium 2>/dev/null || true
systemctl restart {SERVICE_NAME} 2>/dev/null || echo 'No systemd service yet'
echo 'Deploy done'
"""
    run(["ssh", f"{user}@{host}", remote_cmds])
    print("✅ Deploy complete")


def setup_service(host: str, user: str = "root"):
    """创建 systemd 服务."""
    service = f"""[Unit]
Description=Bookbot Sales Daemon
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={REMOTE_DIR}
EnvironmentFile={REMOTE_DIR}/.env
ExecStart=/usr/bin/python3 {REMOTE_DIR}/scripts/sales_daemon.py --workers 30
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", suffix=".service", delete=False) as f:
        f.write(service)
        svc_path = f.name

    run(["scp", svc_path, f"{user}@{host}:/etc/systemd/system/{SERVICE_NAME}.service"])
    os.unlink(svc_path)

    run(["ssh", f"{user}@{host}",
         f"systemctl daemon-reload && systemctl enable {SERVICE_NAME} && systemctl start {SERVICE_NAME}"])
    print(f"✅ Service {SERVICE_NAME} installed and started")


def main():
    parser = argparse.ArgumentParser(description="Deploy Bookbot")
    parser.add_argument("host", help="Server host (e.g. 101.132.104.233)")
    parser.add_argument("--user", default="root")
    parser.add_argument("--setup-service", action="store_true", help="Install systemd service")
    args = parser.parse_args()

    deploy(args.host, args.user)
    if args.setup_service:
        setup_service(args.host, args.user)


if __name__ == "__main__":
    main()
