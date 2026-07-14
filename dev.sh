#!/usr/bin/env bash
set -euo pipefail

cleanup() {
  kill "$CLIENT_PID" "$SERVER_PID" 2>/dev/null || true
}

trap cleanup EXIT INT TERM

(
  cd server
  source .venv/bin/activate
  python3 src/main.py
) &
SERVER_PID=$!

(
  cd client
  npm run dev
) &
CLIENT_PID=$!

wait