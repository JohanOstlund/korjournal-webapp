# Design issue-13: Next.js 14.2.35

## Fakta (kontrollerade 2026-12-28)

- Senaste 14.2.x på npm är **14.2.35** (dist-tag `next-14`). Den är inte markerad `deprecated`, så `npm ci` slutar varna för `next`. Advisories som är kvar på 14.2.35 är rättade först i 15.x och 16.x.
- React 18.3.1, Node 20 och TypeScript passar som de är. Provbygge av hela `web/Dockerfile` med 14.2.35 gick utan kodändringar.
- Provet utloggad `/` och `/settings` → 307 `/login?returnTo=…`, inloggning via `/api/auth/login`, sedan 200 på sidorna och `/api/trips`, var grönt på både 14.2.10 och 14.2.35.

`npm audit --omit=dev` (slutar med exit 1 i alla lägen, så den är inte ett grönt/rött kriterium):

| Läge | Flaggade paket |
|---|---|
| Före, 14.2.10 | 4: `next` (kritisk), `postcss`, `nanoid`, `source-map-js` (höga) |
| 14.2.35 | samma 4, men `next` har färre advisories |
| 14.2.35 + `npm audit fix` | 2: `next` (kritisk), `postcss` (hög) |

`npm audit fix` (utan `--force`) ändrar bara låsfilen: `nanoid` 3.3.20 och `source-map-js` 1.3.0. `postcss` 8.4.31 är exakt låst av `next` och kan bara bytas med `overrides`.

## Ändringen

1. `web/package.json`: `"next": "14.2.35"`, exakt som i dag. `web/package-lock.json` genereras med npm i `node:20-alpine`, inte för hand, följt av `npm audit fix` utan `--force`.
2. `web/next.config.js`: `images: { unoptimized: true }`. Appen använder inte `next/image`; det stänger den oanvända vägen `/_next/image` (404 i provet). PO har sagt ja (`dialog.md`, runda 2).
3. `CHANGELOG.md`: rad under en ny `## [Unreleased]` överst. Releasen är människans, `/release` ger den versionsnummer.

Oförändrat: `web/middleware.ts`, `web/Dockerfile`, `web/entrypoint.sh`, API:t, README (rad 33 säger "Next.js 14", stämmer fortfarande).

## Sömmar

Repot har inga webbtester och får inga nya beroenden för det här. En söm: **den byggda web-imagens HTTP-gränssnitt på port 3000**, med API-imagen bakom. Den täcker middleware, rewriten `/api`, platshållarbytet i `entrypoint.sh` och standalone-bygget, alltså allt uppgraderingen kan ha sönder.

Att veta när man provar:
- Rewriten i `next.config.js` läses **vid bygget**. Imagen pratar alltid med `http://korjournal-api:8080`, så API-containern måste ha det nätverksaliaset. `INTERNAL_API_URL` styr bara middleware vid körning.
- `/login` får inte innehålla `__NEXT_PUBLIC_API_URL__`.

## Bortvalt

- **Next 15/16**: löser resten av advisories, men kräver React 19-genomgång och är enligt issuet ett eget issue.
- **`overrides` för `postcss`**: går emot en exakt låsning i `next`; `postcss` bearbetar bara repots egen CSS vid bygget.
- **`npm audit` i CI**: skulle vara röd direkt.

## Verifiering

Körs från worktreens rot. Källan monteras skrivskyddad och kopieras, så arbetskatalogen ändras inte. Byt `-dev` i `P` mot din roll, så att två roller kan köra samtidigt.

```bash
P=korjournal-issue13-dev
```

CI-jobbet `web`, samt audit:

```bash
timeout 600 docker run --rm --name $P-ci --memory 4g -v "$PWD/web:/src:ro" \
  -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api node:20-alpine sh -c \
  'cp -r /src /w && cd /w && rm -rf node_modules .next && npm ci && npm run build; r=$?; npm audit --omit=dev; exit $r'
```

CI-jobbet `api`:

```bash
trap 'docker stop $P-db $P-api-ci; docker network rm $P-ci' EXIT
docker network create $P-ci
docker run -d --rm --name $P-db --network $P-ci --memory 1g -e MARIADB_ROOT_PASSWORD=ci -e MARIADB_DATABASE=korjournal mariadb:11
until docker exec $P-db healthcheck.sh --connect --innodb_initialized; do sleep 2; done
timeout 600 docker run --rm --name $P-api-ci --network $P-ci --memory 4g -v "$PWD:/src:ro" \
  -e DATABASE_URL="mysql+pymysql://root:ci@$P-db:3306/korjournal?charset=utf8mb4" \
  -e SECRET_KEY=bara-for-ci-0123456789012345678901234567890123456789012345678901234567890 \
  -e ADMIN_USERNAME=admin -e ADMIN_PASSWORD=Bara-for-ci-123 python:3.12 bash -c \
  'cp -r /src/api /src/scripts /tmp/ && cd /tmp/api && pip install -q -r requirements.txt && ../scripts/ci-smoke.sh'
```

Imagen bygger, startar och beter sig rätt: `.team/issue-13/prov/kor.sh` är beviset (exit 0 = grönt, kör även CI-jobbet `web`). Blocket nedan är en snabb manuell kontroll av samma söm. Det skriver ut svarskoder men jämför dem inte (kör som skript, `trap` städar):

```bash
trap 'docker stop $P-web $P-api; docker network rm $P' EXIT
docker build -t $P-web ./web && docker build -t $P-api ./api
docker network create $P
docker run -d --rm --name $P-api --network $P --network-alias korjournal-api --memory 1g \
  -e SECRET_KEY=bara-for-prov-0123456789012345678901234567890123456789 -e ADMIN_USERNAME=admin -e ADMIN_PASSWORD=Bara-for-ci-123 $P-api
docker run -d --rm --name $P-web --network $P --memory 1g \
  -e NEXT_PUBLIC_API_URL=/api -e INTERNAL_API_URL=http://korjournal-api:8080 $P-web
docker run --rm -i --name $P-prov --network $P -e B=http://$P-web:3000 python:3.12 bash -eu <<'PROV'
kod() { curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' "$@"; }
curl -fsS --retry 30 --retry-all-errors --retry-delay 1 $B/api/health; echo
kod $B/                       # 307 .../login?returnTo=%2F
kod $B/settings               # 307 .../login?returnTo=%2Fsettings
kod $B/login                  # 200
curl -s $B/login | grep -c __NEXT_PUBLIC_API_URL__ || true   # 0
kod $B/api/auth/me            # 401, ingen redirect
curl -fsS -c /tmp/j -H 'Content-Type: application/json' -d '{"username":"admin","password":"Bara-for-ci-123"}' $B/api/auth/login; echo
kod -b /tmp/j $B/             # 200
kod -b /tmp/j $B/settings     # 200
kod -b /tmp/j $B/api/trips    # 200
kod "$B/_next/image?url=%2Ficons%2Ficon-192.png&w=64&q=75"   # 404
PROV
```

`docker-publish.yml` körs bara på `v*`-taggar och utlöses inte av sprinten. `ci.yml` har inga `paths`-filter: båda jobben körs på varje PR.
