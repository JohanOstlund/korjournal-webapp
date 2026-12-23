#!/usr/bin/env bash
# Startar API:t (kör från api/, med DATABASE_URL, SECRET_KEY och ADMIN_* satta), loggar in som
# admin och hämtar den inloggade användaren. Bara mot en databas som får slängas.
set -euo pipefail
port="${PORT:-8080}"; base="http://127.0.0.1:$port"; jar="$(mktemp)"
python -m uvicorn app.main:app --port "$port" & pid=$!
trap 'kill $pid; rm -f "$jar"' EXIT
curl -fsS --retry 20 --retry-connrefused --retry-delay 1 "$base/health"; echo

[ "$(curl -s -o /dev/null -w '%{http_code}' "$base/auth/me")" = 401 ] || { echo "FEL: /auth/me är öppen utan inloggning"; exit 1; }
curl -fsS -c "$jar" -H 'Content-Type: application/json' \
  -d "{\"username\":\"$ADMIN_USERNAME\",\"password\":\"$ADMIN_PASSWORD\"}" "$base/auth/login"; echo
curl -fsS -b "$jar" "$base/auth/me" | grep -q "\"$ADMIN_USERNAME\""
echo "OK"
