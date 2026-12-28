#!/usr/bin/env bash
# Kör API:ts testsvit mot en engångs-MariaDB i docker. Argumenten går till pytest.
#   PYTHON=.venv/bin/python scripts/test-api.sh [-k resor]
# Python-miljön behöver api/requirements-dev.txt. Valfritt: NAMN, TIDSGRANS (sekunder).
set -euo pipefail
namn="${NAMN:-korjournal-webapp-test-$$}"
python="${PYTHON:-python3}"
# En relativ sökväg ska gälla därifrån skriptet anropas, inte från api/.
[[ "$python" == */* ]] && python="$(cd "$(dirname "$python")" && pwd)/$(basename "$python")"
cd "$(dirname "$0")/../api"

"$python" -c 'import pytest, pypdf, uvicorn' || { echo "Installera först: $python -m pip install -r api/requirements-dev.txt"; exit 1; }

startad=
trap '[ -z "$startad" ] || docker stop "$namn" >/dev/null' EXIT
trap 'exit 130' INT TERM
docker run -d --rm --name "$namn" --memory 1g --tmpfs /var/lib/mysql \
  -e MARIADB_ROOT_PASSWORD=test -p 127.0.0.1::3306 mariadb:11 >/dev/null
startad=1

slut=$((SECONDS + 90))
until timeout 10 docker exec "$namn" healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1; do
  [ "$SECONDS" -lt "$slut" ] || { echo "MariaDB blev inte klar inom 90 s"; docker logs --tail 30 "$namn"; exit 1; }
  sleep 1
done
port="$(docker port "$namn" 3306/tcp | head -n1 | sed 's/.*://')"

# INT vid tidsgränsen, så att pytest hinner stoppa API-processerna.
TEST_DATABASE_URL="mysql+pymysql://root:test@127.0.0.1:$port/?charset=utf8mb4" \
  timeout --foreground -s INT -k 30 "${TIDSGRANS:-600}" "$python" -m pytest "$@"
