#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -x ".venv/bin/python" ]]; then
  echo "创建虚拟环境..."
  python3 -m venv .venv
  .venv/bin/pip install playwright paramiko
fi

if [[ -z "${BOOKBOT_SERVER_PASSWORD:-}" ]]; then
  echo "请先设置服务器密码: export BOOKBOT_SERVER_PASSWORD='你的密码'"
  exit 1
fi
.venv/bin/python get_cookie_and_upload.py
