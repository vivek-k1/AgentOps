#!/bin/sh
set -eu

export API_INTERNAL_URL="${API_INTERNAL_URL:-http://127.0.0.1:8000}"
export HOSTNAME="${HOSTNAME:-0.0.0.0}"
export AGENTOPS_SYNC_WORKER="${AGENTOPS_SYNC_WORKER:-true}"

alembic upgrade head
python scripts/seed_demo.py

PORT=8000 python -m agentops.api &
api_pid=$!

i=0
until python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')" >/dev/null 2>&1; do
  i=$((i + 1))
  if [ "$i" -ge 60 ]; then
    echo "API did not become healthy" >&2
    kill "$api_pid" || true
    exit 1
  fi
  sleep 1
done

cd /app/web
export PORT="${PORT:-3000}"
exec node apps/web/server.js
