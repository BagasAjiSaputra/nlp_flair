#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

# Ensure Node >= 20/24 in PATH
if [ -d "$HOME/.nvm/versions/node/v24.14.0/bin" ]; then
  export PATH="$HOME/.nvm/versions/node/v24.14.0/bin:$PATH"
fi

echo "=== Menjalankan Backend FastAPI + FLAIR (port 8000) ==="
cd "$BACKEND_DIR"
"$BACKEND_DIR/.venv/bin/uvicorn" app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

cleanup() {
  echo ""
  echo "Menghentikan server..."
  kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Menunggu backend siap..."
for i in $(seq 1 40); do
  if curl -sf "http://127.0.0.1:8000/api/status" >/dev/null 2>&1; then
    echo "Backend siap!"
    break
  fi
  sleep 1
done

echo "=== Menjalankan Frontend Next.js (port 3000) ==="
cd "$FRONTEND_DIR"
npm run dev

