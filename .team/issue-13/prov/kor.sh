#!/usr/bin/env bash
# Engångsprov för ticket 01 (issue #13). Kör: .team/issue-13/prov/kor.sh [statiskt] [http] [webb]
# Utan argument körs allt. Siffrorna i utskriften är specens acceptanskriterier.
# statiskt = 1, 2, 3, 11 och CI-jobbet web (10). http = 4, 8, 9, 10. webb = 5, 6, 7.
# EXTRA=<fil.py> kör ytterligare HTTP-fall mot samma stack (läses bara lokalt).
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; root="$(cd "$here/../../.." && pwd)"
P="${P:-korjournal-issue13-test}"
delar="${*:-statiskt http webb}"
log="$(mktemp)"; tmp="$(mktemp -d)"
stada() {
  docker stop "$P-prov" "$P-web" "$P-api" "$P-statiskt" >/dev/null 2>&1
  docker network rm "$P" >/dev/null 2>&1
  rm -rf "$log" "$tmp"
}
trap stada EXIT
trap 'exit 130' INT TERM
brutet=0

if [[ " $delar " == *" statiskt "* ]]; then
  git -C "$root" show "$(git -C "$root" merge-base HEAD main):web/package-lock.json" > "$tmp/bas-lock.json" || exit 1
  timeout 600 docker run --rm --name "$P-statiskt" --memory 4g -v "$root/web:/src:ro" \
    -v "$root/CHANGELOG.md:/CHANGELOG.md:ro" -v "$tmp/bas-lock.json:/bas-lock.json:ro" \
    -v "$here/statiskt.js:/statiskt.js:ro" -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api \
    node:20-alpine sh -c 'mkdir /w && cd /src && tar c --exclude=node_modules --exclude=.next . | tar x -C /w && cd /w &&
      npm ci >/tmp/ci.log 2>&1; echo $? >/tmp/ci.rc; npm run build >/tmp/build.log 2>&1; echo $? >/tmp/build.rc
      npm audit --omit=dev --json >/tmp/audit.json 2>/dev/null; node /statiskt.js' | tee -a "$log"
  [[ ${PIPESTATUS[0]} == 0 ]] || brutet=1
fi

if [[ " $delar " == *" http "* || " $delar " == *" webb "* ]]; then
  docker build -q -t "$P-web" "$root/web" >/dev/null || { echo "RÖD 10: web-imagen bygger inte" | tee -a "$log"; exit 1; }
  docker build -q -t "$P-api" "$root/api" >/dev/null || exit 1
  docker build -q -t "$P-pw" - >/dev/null <<'DOCKERFILE' || exit 1
FROM mcr.microsoft.com/playwright/python:v1.49.1-noble
RUN pip install --no-cache-dir playwright==1.49.1 pypdf==5.1.0
DOCKERFILE
  docker network create "$P" >/dev/null || exit 1
  docker run -d --rm --name "$P-api" --network "$P" --network-alias korjournal-api --memory 1g \
    -e SECRET_KEY=bara-for-prov-0123456789012345678901234567890123456789 \
    -e ADMIN_USERNAME=admin -e ADMIN_PASSWORD=Bara-for-ci-123 "$P-api" >/dev/null || exit 1
  docker run -d --rm --name "$P-web" --network "$P" --memory 1g \
    -e NEXT_PUBLIC_API_URL=/api -e INTERNAL_API_URL=http://korjournal-api:8080 "$P-web" >/dev/null || exit 1
  extra=(); [[ -n "${EXTRA:-}" ]] && extra=(-v "$(realpath "$EXTRA"):/extra.py:ro")
  # Delar webbens nätrymd: localhost är secure context, så service workern kan registreras.
  timeout 240 docker run --rm --init --name "$P-prov" --network "container:$P-web" --memory 4g \
    -v "$here/stack.py:/stack.py:ro" "${extra[@]}" "$P-pw" python -u /stack.py $delar | tee -a "$log"
  [[ ${PIPESTATUS[0]} == 0 ]] || brutet=1
  # Platshållaren ska vara utbytt överallt efter start (10).
  if kvar=$(docker exec "$P-web" sh -c 'grep -rl __NEXT_PUBLIC_API_URL__ /app/.next; true') && [[ -z "$kvar" ]]; then
    echo "OK  10: ingen platshållare kvar i /app/.next" | tee -a "$log"
  else echo "RÖD 10: platshållare kvar eller containern borta: $kvar" | tee -a "$log"; fi
fi

ok=$(grep -c '^OK ' "$log"); rod=$(grep -c '^RÖD' "$log")
echo "KLART: $((ok+rod)) kontroller, $rod röda, delar: $delar, avbrutna delar: $brutet, tid ${SECONDS}s"
[[ $rod == 0 && $brutet == 0 && $ok -gt 0 ]]
