#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
docker info >/dev/null
curl -fsS http://127.0.0.1:11434/api/tags >/dev/null || { echo "Start Ollama first."; exit 1; }
PM_TOKEN=$(.venv/bin/python -c 'import secrets; print(secrets.token_hex(32))')
export PM_TOKEN
.venv/bin/python mac_rpc.py &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
kill -0 "$pid"
docker compose up --build -d --wait --wait-timeout 90
echo "Chat http://127.0.0.1:8780/ | Dashboard http://127.0.0.1:8780/dashboard"
trap 'exit 0' TERM INT
trap 'docker compose down; kill "$pid" 2>/dev/null || true' EXIT
wait "$pid"
