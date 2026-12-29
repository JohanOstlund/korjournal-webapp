---
name: deploy
description: Deploya körjournalen — images, databasuppgradering och nginx-grinden i rätt ordning. Använd när ändringar ska ut i produktion.
argument-hint: [pull|build] (default: pull — färdiga images från ghcr)
---

Deploya körjournalen. Läge: $ARGUMENTS (default: `pull`).

- **`pull`** — hämta de images CI byggde på senaste taggen. Det normala efter `/release`.
- **`build`** — bygg lokalt från arbetsträdet. För att testa innan en release; publicerar ingenting.

## ⚠️ Compose-anropet

Produktionen kör **båda** filerna överlagrade. Kör alltid:

```
docker compose -f docker-compose.yml -f docker-compose.prod.yml <kommando>
```

`docker-compose.prod.yml` ensam har `DATABASE_URL` bortkommenterad, vilket
betyder SQLite. Kör man bara den byter man tyst ut MariaDB på NAS:en mot en tom
databas i containern — resorna ser ut att vara borta. Verifiera vid tveksamhet:

```
docker inspect korjournal-api --format '{{index .Config.Labels "com.docker.compose.project.config_files"}}'
```

## Steg

1. **Hämta eller bygg images.** Inget startas om än.

   ```
   # pull
   docker compose -f docker-compose.yml -f docker-compose.prod.yml pull

   # build
   docker compose -f docker-compose.yml -f docker-compose.prod.yml build
   ```

2. **Uppgradera databasen** — alltid, före `up -d`. `create_all` vid start skapar
   saknade tabeller men ändrar aldrig befintliga. Kommandot går att köra även när
   inget har ändrats, och går att köra om efter ett avbrott.

   Säkerhetskopia först, utanför repot (det är publikt):

   ```
   E() { sed -n "s/^$1=//p" .env | sed -E "s/^\"([^\"]*)\".*/\1/;t;s/^'([^']*)'.*/\1/;t;s/[[:space:]]+#.*//;s/[[:space:]]+$//"; }
   PORT=$(E NAS_DB_PORT)
   (umask 077; MYSQL_PWD="$(E NAS_DB_PASS)" docker run --rm -e MYSQL_PWD mariadb:11 mariadb-dump \
     -h "$(E NAS_DB_HOST)" -P "${PORT:-3306}" -u "$(E NAS_DB_USER)" --single-transaction \
     "$(E NAS_DB_NAME)" > ~/korjournal-fore-$(date +%F-%H%M%S).sql)
   ```

   Kontrollera att filen inte är tom. Dumpen skriver mätarställningarna med sex siffror: återläst saknar den de
   dolda decimalerna.

   Stoppa sedan API:t och uppgradera:

   ```
   docker compose -f docker-compose.yml -f docker-compose.prod.yml stop api
   docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm --no-deps api alembic upgrade head
   ```

   Utskriften ska ha raden `Databas: mysql` följd av databasens namn
   (`Databas: mariadb` om `DATABASE_URL` börjar så). Står det `Databas: sqlite`
   saknas en `-f`-fil: **starta inte API:t**, kör om med rätt filer.

   Migrerar mot produktionsdatabasen och blockeras det av auto-mode-klassificeraren:
   lämna kommandot till Johan, kör inte runt det.

3. **Starta.**

   ```
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
   ```

   `korjournal-api` ska bli `healthy` innan `korjournal-web` startar — det är
   inlagt som `depends_on: condition: service_healthy`.

4. **Röktesta skarpt.** Inte bara att containrarna lever:

   ```
   for p in /login /manifest.webmanifest /sw.js /api/health; do
     printf '%-24s %s\n' "$p" "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3001$p --max-time 10)"
   done
   ```

   Och en inloggning genom `/api` (samma origin), med lösenordet läst ur `.env`
   utan att skrivas ut. Kontrollera att `Set-Cookie` har `Max-Age` — saknas den
   är sessionen tillbaka till att dö när iOS dödar PWA:n:

   ```
   U=$(grep -E '^ADMIN_USERNAME=' .env | cut -d= -f2- | awk '{print $1}')
   P=$(grep -E '^ADMIN_PASSWORD=' .env | cut -d= -f2- | awk '{print $1}')
   curl -s -i -X POST http://127.0.0.1:3001/api/auth/login -H 'Content-Type: application/json' \
     -d "{\"username\":\"$U\",\"password\":\"$P\"}" | grep -i '^set-cookie:' | sed -E 's/(session=)[^;]+/\1<TOKEN>/'
   ```

   Rör ändringen databasen: hämta även `/api/settings` och `/api/trips` med
   cookien, så att schemat bevisligen fungerar mot den skarpa databasen.

5. **nginx-grinden** — bara om `scripts/deploy-access.sh` eller vhosten ändrats.

   Skriptet kräver sudo-lösenord och kan inte köras non-interaktivt. Lämna det
   till Johan med `!`-prefix så hamnar utdatan i samtalet:

   ```
   ! sudo -v && scripts/deploy-access.sh
   ```

   Skriptet backar upp, kör `nginx -t`, återställer vid fel, och verifierar
   sedan grinden från 127.0.0.1 (som med flit ligger utanför LAN-undantaget).
   Läs igenom dess fyra OK/FEL-rader innan du kallar deployen klar.

6. **Kontrollera externt läge.** Appen ska vara nåbar utifrån **bara** bakom
   grinden:

   ```
   HOST=$(sed -n 's|^PUBLIC_ORIGIN=https\?://||p' .env | cut -d'#' -f1 | tr -d ' "')
   curl -sk -o /dev/null -w '%{http_code}\n' --resolve "$HOST:443:127.0.0.1" \
     "https://$HOST/api/health"
   ```

   404 utan cookie är rätt svar. Får du 200 utan cookie är grinden inte uppe —
   säg det rakt ut i stället för att rapportera en lyckad deploy.

## Ordningen spelar roll

Hämta image → säkerhetskopia → stoppa API:t → uppgradera → starta → grind.
Grinden sist är säkert eftersom den gamla vhosten 404:ar på `/api` ändå, så det
finns inget fönster där appen fungerar utifrån utan grind. Uppgraderingen före
`up -d` är däremot inte förhandlingsbar.
