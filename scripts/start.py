#!/usr/bin/env python3
"""
Bookbot Enterprise - 一键启动脚本

Usage:
    python scripts/start.py              # 启动所有服务
    python scripts/start.py --stop       # 停止所有服务
    python scripts/start.py --status     # 查看状态
    python scripts/start.py --logs       # 查看日志
"""

import argparse
import os
import subprocess
import sys
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PID_FILE = "/tmp/bookbot.pid"
LOG_FILE = "/opt/bookbot/data/bookbot.log"


def run(cmd: str, check: bool = False):
    """Run shell command."""
    print(f"  $ {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"  ❌ Command failed: {cmd}")
        print(f"     stderr: {result.stderr}")
    return result


def start():
    """Start Bookbot services."""
    print("=" * 60)
    print("  🚀 Starting Bookbot Enterprise")
    print("=" * 60)
    print()

    # Check if already running
    if os.path.exists(PID_FILE):
        print("⚠️  Bookbot is already running")
        print(f"   PID file: {PID_FILE}")
        return

    # Ensure data dir exists
    os.makedirs("/opt/bookbot/data", exist_ok=True)

    # Check environment
    env_file = "/opt/bookbot/.env"
    if os.path.exists(env_file):
        print("✅ Environment file found")
    else:
        print("⚠️  Environment file not found. Create .env first:")
        print("   cp /opt/bookbot/.env.example /opt/bookbot/.env")
        print("   # Edit .env and add your LLM API key")
        return

    # Check cookie
    if os.path.exists("/opt/bookbot/xianyu_cookies.json"):
        print("✅ Xianyu cookie found")
    else:
        print("⚠️  Xianyu cookie not found. Login first:")
        print("   python /opt/bookbot/save_cookie.py")
        return

    # Start service
    print("\n📦 Starting service...")
    result = run(f"cd /opt/bookbot && PYTHONPATH=/opt/bookbot nohup python3 /opt/bookbot/scripts/enterprise.py > {LOG_FILE} 2>&1 & echo $! > {PID_FILE}")

    if result.returncode == 0:
        print(f"✅ Bookbot started!")
        print(f"   PID: {open(PID_FILE).read().strip()}")
        print(f"   Log: {LOG_FILE}")
        print(f"\n📊 Monitor: http://101.132.104.233:8080/health")
    else:
        print("❌ Failed to start")


def stop():
    """Stop Bookbot services."""
    print("=" * 60)
    print("  🛑 Stopping Bookbot Enterprise")
    print("=" * 60)

    if not os.path.exists(PID_FILE):
        print("⚠️  Bookbot is not running")
        return

    with open(PID_FILE) as f:
        pid = f.read().strip()

    run(f"kill {pid} 2>/dev/null; rm -f {PID_FILE}")
    print("✅ Stopped")


def status():
    """Show service status."""
    print("=" * 60)
    print("  📊 Bookbot Status")
    print("=" * 60)

    if os.path.exists(PID_FILE):
        with open(PID_FILE) as f:
            pid = f.read().strip()
        print(f"✅ Running (PID: {pid})")
    else:
        print("❌ Not running")

    # Check VNC
    vnc_result = run("pgrep -f Xtigervnc").stdout.strip()
    if vnc_result:
        print(f"✅ VNC running (PID: {vnc_result})")
    else:
        print("❌ VNC not running")

    # Check files
    files = {
        ".env": "/opt/bookbot/.env",
        "cookie": "/opt/bookbot/xianyu_cookies.json",
    }
    for name, path in files.items():
        if os.path.exists(path):
            print(f"✅ {name}: {path}")
        else:
            print(f"❌ {name}: not found")


def logs():
    """Show recent logs."""
    if os.path.exists(LOG_FILE):
        run(f"tail -50 {LOG_FILE}")
    else:
        print(f"Log file not found: {LOG_FILE}")


def main():
    parser = argparse.ArgumentParser(description="Bookbot Enterprise Manager")
    parser.add_argument("--stop", action="store_true", help="Stop services")
    parser.add_argument("--status", action="store_true", help="Show status")
    parser.add_argument("--logs", action="store_true", help="Show logs")
    args = parser.parse_args()

    if args.stop:
        stop()
    elif args.status:
        status()
    elif args.logs:
        logs()
    else:
        start()


if __name__ == "__main__":
    main()
