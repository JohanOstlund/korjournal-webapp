#!/usr/bin/env bash
# Spike: håller designen (uvicorn-process + egna databaser i MariaDB + låtsas-HA)? Engångsprov.
# Användning: PYTHON=/sökväg/till/venv/bin/python kor.sh   (venv med api/requirements.txt + pypdf)
set -euo pipefail
rot="$(cd "$(dirname "$0")/../../.." && pwd)"
namn="korjournal-webapp-issue-14-spike-$$"
trap 'docker stop -t 2 "$namn" >/dev/null 2>&1 || true' EXIT
docker run -d --rm --name "$namn" --memory 1g -p 127.0.0.1::3306 --tmpfs /var/lib/mysql \
  -e MARIADB_ROOT_PASSWORD=test mariadb:11 >/dev/null
until docker exec "$namn" healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1; do sleep 0.5; done
port="$(docker port "$namn" 3306/tcp | cut -d: -f2)"
docker exec "$namn" mariadb -uroot -ptest -e 'create database ny; create database gammal'
cd "$rot/api"
DB="mysql+pymysql://root:test@127.0.0.1:$port" timeout 180 "${PYTHON:-python}" -u "$rot/.team/issue-14/spikes/spike.py"
