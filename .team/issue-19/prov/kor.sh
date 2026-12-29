#!/usr/bin/env bash
# Acceptansprov för issue #19. Kör: .team/issue-19/prov/kor.sh [chromium] [webkit] [langsam] [sidor]
# chromium, webkit och langsam hör till ticket 01, sidor till ticket 02.
# Utan argument körs allt. FALL=namn1,namn2 väljer enskilda fall (fallen står i prov.py).
# WEB=<mapp> bygger webben från en annan källmapp.
# Varje del får egen webb, eget API (tom databas) och eget låtsas-HA, och delarna körs samtidigt.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; root="$(cd "$here/../../.." && pwd)"
P="${P:-korjournal-issue19-prov}"
delar="${*:-chromium webkit langsam sidor}"
mkdir -p "$HOME/.cache"; tmp="$(mktemp -d -p "$HOME/.cache" issue19-prov.XXXXXX)"
stada() {
  for d in $delar; do
    docker stop "$P-$d" "$P-$d-api" "$P-$d-web" >/dev/null 2>&1
    docker network rm "$P-$d" >/dev/null 2>&1
  done
  rm -rf "$tmp"
}
trap stada EXIT
trap 'exit 130' INT TERM

docker build -q -t "$P-img-web" "${WEB:-$root/web}" >/dev/null || { echo "RÖD bygge: web-imagen bygger inte"; exit 1; }
docker build -q -t "$P-img-api" "$root/api" >/dev/null || { echo "RÖD bygge: api-imagen bygger inte"; exit 1; }
docker build -q -t "$P-img-pw" - >/dev/null <<'DOCKERFILE' || exit 1
FROM mcr.microsoft.com/playwright/python:v1.49.1-noble
RUN pip install --no-cache-dir playwright==1.49.1
DOCKERFILE
SECONDS=0

kor_del() {
  local d="$1"
  docker network create "$P-$d" >/dev/null || return 1
  # API och prov delar webbens nätrymd: localhost är webben, och API:t når låtsas-HA på 127.0.0.1.
  docker run -d --rm --name "$P-$d-web" --network "$P-$d" --network-alias korjournal-api --memory 1g \
    -e NEXT_PUBLIC_API_URL=/api -e INTERNAL_API_URL=http://korjournal-api:8080 "$P-img-web" >/dev/null || return 1
  docker run -d --rm --name "$P-$d-api" --network "container:$P-$d-web" --memory 1g \
    -e SECRET_KEY=bara-for-prov-0123456789012345678901234567890123456789 \
    -e ADMIN_USERNAME=admin -e ADMIN_PASSWORD=Bara-for-ci-123 "$P-img-api" >/dev/null || return 1
  timeout 280 docker run --rm --init --name "$P-$d" --network "container:$P-$d-web" --memory 4g \
    -e FALL="${FALL:-}" -e PYTHONDONTWRITEBYTECODE=1 \
    -v "$here/prov.py:/prov/prov.py:ro" -v "$root/api/tests/fake_ha.py:/prov/fake_ha.py:ro" \
    "$P-img-pw" python -u /prov/prov.py "$d"
}

pids=()
for d in $delar; do kor_del "$d" > >(tee "$tmp/$d.log") 2>&1 & pids+=($!); done
brutet=0
for p in "${pids[@]}"; do wait "$p" || brutet=$((brutet+1)); done
sleep 1
ok=$(cat "$tmp"/*.log | grep -c '^OK '); rod=$(cat "$tmp"/*.log | grep -c '^RÖD')
echo "KLART: $((ok+rod)) fall, $ok gröna, $rod röda, delar: $delar, avbrutna delar: $brutet, tid ${SECONDS}s (utan bygge)"
[[ $rod == 0 && $brutet == 0 && $ok -gt 0 ]]
