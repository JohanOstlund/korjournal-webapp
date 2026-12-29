#!/usr/bin/env bash
# Spike: klarar webbens /api-rewrite ett API-svar som dröjer 35 s, som force-update-and-poll alltid gör?
# Kör: .team/issue-19/spikes/proxy-tidsgrans.sh [web-image]
set -uo pipefail
P=korjournal-issue19-spike; bild="${1:-ghcr.io/johanostlund/korjournal-web:latest}"
trap 'docker stop $P-web $P-api >/dev/null 2>&1; docker network rm $P >/dev/null 2>&1' EXIT
docker network create --internal $P >/dev/null || exit 1
docker run -d --rm --name $P-api --network $P --network-alias korjournal-api --memory 256m python:3.12-slim python -c '
import time
from http.server import *
class H(BaseHTTPRequestHandler):
    def do_POST(s):
        time.sleep(int(s.path.rsplit("/", 1)[1])); s.send_response(200); s.end_headers(); s.wfile.write(b"{\"value_km\": 1}")
ThreadingHTTPServer(("", 8080), H).serve_forever()' >/dev/null || exit 1
docker run -d --rm --name $P-web --network $P --memory 1g -e NEXT_PUBLIC_API_URL=/api "$bild" >/dev/null || exit 1
sleep 4
for s in 1 35; do
  timeout 60 docker exec $P-web node -e '
    const t = Date.now();
    fetch("http://localhost:3000/api/sov/'$s'", {method: "POST", body: "{}"}).then(async r =>
      console.log("API svarar efter '$s' s ->", r.status, await r.text(), "efter", Math.round((Date.now() - t) / 1000), "s"))'
done
