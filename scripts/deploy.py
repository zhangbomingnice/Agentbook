#!/usr/bin/env python3
"""
Deploy script for Bookbot agent on a Linux server.

Usage:
    python scripts/deploy.py user@server_ip
    python scripts/deploy.py user@server_ip --path /opt/bookbot

Features:
- Syncs code to server via rsync
- Installs Python deps
- Sets up systemd service for auto-restart
- Creates venv on server
"""

import argparse
import os
import subprocess
import sys


def run(cmd: str, check: bool = True):
    print(f"  $ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=False)
    if check and r.returncode != 0:
        print(f"  ❌ Command failed: {cmd}")
        sys.exit(1)
    return r


def deploy(target: str, remote_path: str, dry_run: bool = False):
    """Deploy to remote server."""
    print(f"\n{'='*50}")
    print(f"  🚀 Deploying Bookbot")
    print(f"  Target: {target}:{remote_path}")
    print(f"  Dry run: {dry_run}")
    print(f"{'='*50}\n")

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # 1. Create remote directory
    if not dry_run:
        run(f"ssh {target} 'mkdir -p {remote_path}'")

    # 2. Sync files
    print("\n📦 Syncing code...")
    excludes = "--exclude='.git' --exclude='__pycache__' --exclude='*.pyc' --exclude='.env'"
    cmd = f"rsync -avz {excludes} {base_dir}/ {target}:{remote_path}/"
    if dry_run:
        cmd += " --dry-run"
    run(cmd)

    # 3. Setup on server
    if not dry_run:
        print("\n🔧 Setting up server environment...")
        run(f"ssh {target} 'cd {remote_path} && python3 -m venv venv'")
        run(f"ssh {target} 'cd {remote_path} && source venv/bin/activate && pip install -r requirements.txt'")
        run(f"ssh {target} 'cd {remote_path} && playwright install chromium'")
        run(f"ssh {target} 'cd {remote_path} && mkdir -p data/downloads'")

    print("\n✅ Deploy complete!")
    print(f"\nTo run on server:")
    print(f"  ssh {target}")
    print(f"  cd {remote_path}")
    print(f"  source venv/bin/activate")
    print(f"  python scripts/run_agent.py --daemon")


def main():
    parser = argparse.ArgumentParser(description="Deploy Bookbot to remote server")
    parser.add_argument("target", help="SSH target (user@host)")
    parser.add_argument("--path", default="/opt/bookbot", help="Remote path")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    deploy(args.target, args.path, args.dry_run)


if __name__ == "__main__":
    main()
