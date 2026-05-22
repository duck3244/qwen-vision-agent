#!/bin/bash
# 백엔드(FastAPI :8000) + 프론트엔드(Vite :5173)를 동시에 기동한다.
# conda 환경(py311_pt)을 먼저 활성화한 뒤 실행하세요.
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

command -v uvicorn >/dev/null || { echo "uvicorn을 찾을 수 없습니다. conda 환경을 활성화하세요."; exit 1; }
command -v npm     >/dev/null || { echo "npm을 찾을 수 없습니다 (Node 18)."; exit 1; }

echo ">>> 백엔드 기동: http://localhost:8000"
( cd "$ROOT/backend" && uvicorn api.main:app --host 0.0.0.0 --port 8000 ) &
BACKEND_PID=$!

echo ">>> 프론트엔드 기동: http://localhost:5173"
( cd "$ROOT/frontend" && npm run dev ) &
FRONTEND_PID=$!

# Ctrl+C 시 두 프로세스 모두 종료
trap 'echo; echo ">>> 종료 중..."; kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null' EXIT INT TERM

wait
