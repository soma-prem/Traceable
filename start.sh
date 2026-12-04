#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
  echo "Frontend dependencies are missing. Run: npm --prefix frontend install" >&2
  exit 1
fi

PYTHON=""
for candidate in \
  "$ROOT/.venv/bin/python" \
  "$ROOT/backend/.venv/bin/python" \
  "$ROOT/backend/venv/bin/python"; do
  if [[ -x "$candidate" ]]; then
    PYTHON="$candidate"
    break
  fi
done

if [[ -z "$PYTHON" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    PYTHON="$(command -v python3)"
  elif command -v python >/dev/null 2>&1; then
    PYTHON="$(command -v python)"
  else
    echo "Python was not found. Create a virtual environment and install backend/requirements.txt." >&2
    exit 1
  fi
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "npm was not found. Install Node.js and npm first." >&2
  exit 1
fi

echo "Starting Java Practice Lab backend and frontend. Press Ctrl+C to stop both."
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:5173"
(
  cd "$ROOT/backend"
  exec "$PYTHON" -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
) &
BACKEND_PID=$!
(
  cd "$ROOT/frontend"
  exec npm run dev -- --host localhost
) &
FRONTEND_PID=$!

cleanup() {
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

wait "$BACKEND_PID" "$FRONTEND_PID"
