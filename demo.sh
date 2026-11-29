#!/usr/bin/env bash
# Usage:
#   ./demo.sh          reset data, start the app, warm the cache, open the browser
#   ./demo.sh test     run the test suite
# Port defaults to 5001 (macOS uses 5000 for AirPlay). Override: PORT=5000 ./demo.sh
set -e
PORT="${PORT:-5001}"
export WEB_PORT="$PORT"

if [ "$1" = "test" ]; then
  docker compose build web
  docker compose run --rm --no-deps web python -m pytest -v
  exit 0
fi

echo "Resetting containers and saved data..."
docker compose down -v

echo "Building and starting on port $PORT..."
docker compose up -d --build

echo "Waiting for the app to be ready..."
ready=0
for i in $(seq 1 40); do
  if curl -fs "http://localhost:$PORT/api/health" >/dev/null; then ready=1; break; fi
  sleep 1
done
if [ "$ready" -ne 1 ]; then
  echo "App did not start. Check: docker compose logs web"
  exit 1
fi

echo "Loading standings so the first page view is fast..."
curl -fs "http://localhost:$PORT/api/drivers" >/dev/null || echo "(standings not loaded yet; Jolpica may be slow)"

echo "Opening http://localhost:$PORT"
open "http://localhost:$PORT"   # on Windows/Linux, just open the URL yourself