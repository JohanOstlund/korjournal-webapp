#!/usr/bin/env bash
# Engångsprov för ticket 01 (issue #15). Kör: .team/issue-15/prov/kor.sh [statiskt] [http] [webb] [webkit]
# Utan argument körs allt. Siffrorna i utskriften är specens acceptanskriterier (.scratch/issue-15/spec.md).
# statiskt = 1, 2, 3 (CI-jobbet web, spårade filer), 13. http = 3, 4, 9, 11, 12. webb/webkit = 3, 5-10.
# NOT-rader är noteringar (baslinje mot efter), inte kontroller. P=<prefix> byter container- och imagenamn.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; root="$(cd "$here/../../.." && pwd)"
P="${P:-korjournal-issue15-test}"
delar="${*:-statiskt http webb webkit}"
mkdir -p "$HOME/.cache"; tmp="$(mktemp -d -p "$HOME/.cache" issue15-prov.XXXXXX)"; log="$tmp/logg"; : > "$log"
stada() {
  docker stop "$P-prov" "$P-web" "$P-api" "$P-statiskt" >/dev/null 2>&1
  docker network rm "$P" >/dev/null 2>&1
  rm -rf "$tmp"
}
trap stada EXIT
trap 'exit 130' INT TERM
brutet=0

if [[ " $delar " == *" statiskt "* ]]; then
  git -C "$root" ls-files web > "$tmp/sparade"
  timeout 600 docker run --rm --name "$P-statiskt" --memory 4g -v "$root/web:/src/web:ro" \
    -v "$root/CHANGELOG.md:/CHANGELOG.md:ro" -v "$root/README.md:/README.md:ro" -v "$tmp/sparade:/sparade:ro" \
    -v "$here/statiskt.js:/statiskt.js:ro" -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api \
    node:20-alpine sh -c 'mkdir /w && cd /src/web && tar c --exclude=node_modules --exclude=.next . | tar x -C /w && cd /w &&
      npm ci >/tmp/ci.log 2>&1; echo $? >/tmp/ci.rc; npm run build >/tmp/build.log 2>&1; echo $? >/tmp/build.rc
      npm audit --omit=dev --json >/tmp/audit.json 2>/dev/null; node /statiskt.js' | tee -a "$log"
  [[ ${PIPESTATUS[0]} == 0 ]] || brutet=1
fi

if [[ " $delar " =~ \ (http|webb|webkit)\  ]]; then
  docker build -q -t "$P-web" "$root/web" >/dev/null || { echo "RÖD 3: web-imagen bygger inte"; exit 1; }
  docker build -q -t "$P-api" "$root/api" >/dev/null || exit 1
  docker build -q -t "$P-pw" - >/dev/null <<'DOCKERFILE' || exit 1
FROM mcr.microsoft.com/playwright/python:v1.49.1-noble
RUN pip install --no-cache-dir playwright==1.49.1 pypdf==5.1.0
DOCKERFILE
  docker network create "$P" >/dev/null || exit 1
  # Nytt API per del: inloggningen är hastighetsbegränsad (5 per minut), och varje del får en tom databas.
  starta_api() {
    docker stop "$P-api" >/dev/null 2>&1
    for _ in $(seq 50); do docker inspect "$P-api" >/dev/null 2>&1 || break; sleep 0.2; done
    docker run -d --rm --name "$P-api" --network "$P" --network-alias korjournal-api --memory 1g \
      -e SECRET_KEY=bara-for-prov-0123456789012345678901234567890123456789 \
      -e ADMIN_USERNAME=admin -e ADMIN_PASSWORD=Bara-for-ci-123 "$P-api" >/dev/null
  }
  starta_api || exit 1
  docker run -d --rm --name "$P-web" --network "$P" --memory 1g \
    -e NEXT_PUBLIC_API_URL=/api -e INTERNAL_API_URL=http://korjournal-api:8080 "$P-web" >/dev/null || exit 1
  for del in http webb webkit; do
    [[ " $delar " == *" $del "* ]] || continue
    starta_api || exit 1
    # Delar webbens nätrymd: localhost är secure context, så service workern kan registreras.
    timeout 150 docker run --rm --init --name "$P-prov" --network "container:$P-web" --memory 4g \
      -v "$here/stack.py:/stack.py:ro" "$P-pw" python -u /stack.py "$del" | tee -a "$log"
    [[ ${PIPESTATUS[0]} == 0 ]] || { brutet=1; docker stop "$P-prov" >/dev/null 2>&1; }
  done
  if kvar=$(docker exec "$P-web" sh -c 'grep -rl __NEXT_PUBLIC_API_URL__ /app/.next; true') && [[ -z "$kvar" ]]; then
    echo "OK  3: ingen platshållare kvar i /app/.next" | tee -a "$log"
  else echo "RÖD 3: platshållare kvar eller containern borta: $kvar" | tee -a "$log"; fi
  # Serverloggen: fel som inte syns i webbläsaren.
  docker logs "$P-web" 2>&1 | grep -iE 'error|warn|deprecat' | head -10 | sed 's/^/NOT webbloggen: /'
fi

ok=$(grep -c '^OK ' "$log"); rod=$(grep -c '^RÖD' "$log")
echo "KLART: $((ok+rod)) kontroller, $rod röda, delar: $delar, avbrutna delar: $brutet, tid ${SECONDS}s"
[[ $rod == 0 && $brutet == 0 && $ok -gt 0 ]]
