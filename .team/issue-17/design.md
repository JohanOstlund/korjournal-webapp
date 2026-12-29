# Design issue-17

Km-kolumnerna blir `DOUBLE`. Migrationerna följer med i API-imagen, och `alembic upgrade head` i en engångscontainer blir det enda sättet att uppgradera en databas. Uppgraderingen ger också tillbaka decimaler som i dag är dolda.

**Kört** = provat 2026-12-29 mot engångscontainrar med en kopia av koden (`spikes/uppgradering.sh`, `spikes/003_spike.py`). Resten är läst i koden.
Hela sviten mot kopian (före justeringen av D2 och D4): 181 gröna och en röd, xfail-testet som nu går igenom (väntat, markeringen är strikt).

## 1. Nuläge

| Vad | Var |
|---|---|
| Km-kolumner som är `FLOAT` | `api/app/models.py`: `OdometerSnapshot.value_km` (37, `NOT NULL`), `Trip.start_odometer_km`, `end_odometer_km`, `distance_km` (53-55), `TripTemplate.default_distance_km` (84) |
| Andra `FLOAT`-kolumner | `Place.lat`, `lon` (29-30). Ingen kod skriver dit. **Orörda** |
| Avrundningsmarginalen | `api/app/main.py`: `float_slack` (278-282), parametern `start_odo_slack` (286, 290), anropet i `finish_trip` (866-868), `max(d, 0)` i `odo_delta_distance` (275-276) |
| Xfail | `api/tests/test_resor.py:206`. Testerna på rad 184 och 196 beskriver marginalen och skrivs om |
| Ingen väg att uppgradera | `api/Dockerfile` kopierar bara `app/`. Paketet `alembic` finns i imagen, men inte `alembic.ini` eller migrationerna. En databas skapad av `create_all` har ingen `alembic_version`, så 001 faller på en kolumn som redan finns |

**Bara MariaDB/MySQL är drabbat.** PostgreSQL har redan `double precision` (**kört**) och SQLite sparar alltid 8 byte.

**Issuet har fel på två punkter:**
- Ett rakt typbyte gör 12,3 till 12,300000190734863. Värdena måste avrundas i samma migration (**kört**).
- Redan sparade värden går oftast att återskapa. `FLOAT` har kvar decimalen, det är läsningen som visar sex siffror: 123457 blir 123456,7 igen (**kört**). Undantag: värden som skrivits in på nytt som heltal, och databaser som lästs tillbaka från en dump.

## 2. Beslut

### D1. Uppgraderingsvägen (ADR 0001)
- `api/Dockerfile`: `COPY alembic.ini ./` och `COPY alembic ./alembic`.
- 001 och 002 hoppar över sig själva om tabellen saknas eller kolumnen finns. Då går samma kommando att köra på en databas från före 001, på dagens omärkta, på en tom och på en redan uppgraderad (alla **kört**). Ingen `alembic stamp` behövs.
- `scripts/migrate-ha-vehicle-reg.sh` tas bort: 002 gör samma sak.

Kommandot, med samma `-f`-filer som driften använder:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm --no-deps api alembic upgrade head
```

`compose run` fungerar trots `container_name`, både när API:t körs och när det är stoppat (**kört**).

**Ordning i dokumenten:** hämta image → säkerhetskopia → `stop api` → uppgradera → `up -d`. Den gamla imagen fungerar med `DOUBLE`, så det går att backa utan att backa databasen.

**Säkerhetskopian:** `mariadb-dump` skriver `FLOAT` med sex siffror, så en återläst dump ger 123457 även efter uppgradering (**kört**). Den räddar journalen som den visas i dag, men inte de dolda decimalerna. Det ska stå i README.

### D2. Migration 003
Bara på `mysql`/`mariadb`. Per tabell, för km-kolumner som är `float` eller `decimal`:

1. `MODIFY` till `DECIMAL(65,12)`
2. `UPDATE t SET x = IF(ABS(x) < 100000, CAST(CAST(x AS FLOAT) AS CHAR), ROUND(x, 1)) WHERE x <> 0`
3. `MODIFY` till `DOUBLE`, med `NOT NULL` kvar på `value_km`

- **Under 100 000 läses värdet exakt som före**, eftersom databasens egen text för `FLOAT` används. `ROUND` till sex siffror duger inte: 1024,125 läses i dag som 1024,12 men blir 1024,13. Av cirka 64 700 värden, varav många exakta halvor, blev 547 fel med `ROUND` och 0 med text. Samma resultat på MariaDB 10.5 och 11 och MySQL 8.0 (**kört**).
- **Hela specens värdetabell håller** i alla fem kolumnerna: riktiga `FLOAT`-kolumner, spiken som den är committad, `alembic upgrade head` två gånger, läst genom API:ts databasdrivrutin på MariaDB 11 och 10.5 (**kört**). 12345,67 läses 12345,7 både före och efter. Testarens mätning i `risks.md` gäller den tidigare varianten med sju siffror.
- **Från 100 000** återställs en decimal. Gränsen går på det sparade värdet: 99999,96 läses i dag som 100000 och förblir 100000 (**kört**).
- **Mellansteget** gör en avbruten körning möjlig att köra om: typen visar vad som är kvar, och steg 2 två gånger ger samma värde (**kört**). Med `DOUBLE` direkt går en halvfärdig kolumn inte att skilja från en färdig.
- **Kolumner som redan är `DOUBLE` rörs aldrig**, så nya värden avrundas inte.
- `distance_km` räknas inte om (PO, fråga C).
- **`downgrade` gör inget** (PO): `FLOAT` skulle kasta decimaler, och äldre API-versioner fungerar med `DOUBLE`.
- **Utskrift:** 003 skriver vilka kolumner den ändrar. `alembic/env.py` skriver databastyp och databasnamn (`engine.dialect.name`, `engine.url.database`), aldrig hela URL:en. `env.py` hör till ticket 1.

**Fel databas (ticket 1).** Med fel `-f`-filer går kommandot mot SQLite och lyckas, eftersom 001 och 002 hoppar över tabeller som saknas. Det får inte bli ett fel: SQLite och en tom databas är tillåtna. I stället ska det synas:
- `env.py` skriver raden `Databas: <typ> <namn>` före migrationerna, med en logger under `alembic.` så att `alembic.ini` släpper igenom den.
- Saknas tabellen `users` skriver 001 att databasen är tom och att inget uppgraderas.
- README och `/deploy`: raden ska börja `Databas: mysql` för den som har MariaDB eller MySQL (`mariadb` om `DATABASE_URL` börjar så). Står det `sqlite` saknas en `-f`-fil: starta inte API:t, kör om med rätt filer.

### D3. Koden
- `models.py`: `Double` (SQLAlchemy 2.0) på de fem kolumnerna.
- `main.py`: `float_slack`, parametern och `max(d, 0)` bort. Villkoret blir `end_odo < start_odo`. Alla som anropar `odo_delta_distance` har redan nekat ett lägre slutvärde. `math` används fortfarande.
- Webben och exporterna ändras inte: de skriver ut talet som det är.

### D4. Ny API-version mot en databas som inte uppgraderats
Den startar, men avrundar som förut, och utan marginalen nekas en resa med start och slut 123456,7. Skyddet är ordningen i dokumenten och en **varning i loggen vid start**:

- En funktion i `main.py`, anropad i `lifespan` efter `create_all`. På `mysql`/`mariadb` läser den kolumntyperna med `sqlalchemy.inspect` och varnar om någon av de fem inte är `mysql.DOUBLE` (**kört**: alla fem före, inga efter). Då täcks även en avbruten uppgradering.
- `logger.warning` med kolumnerna och kommandot `alembic upgrade head`, med hänvisning till README för compose-filerna.
- Hela kontrollen i `try/except Exception` som loggar och går vidare. Den ändrar aldrig schemat.
- Typerna jämförs, inte `alembic_version`: en databas skapad av `create_all` är omärkt men rätt och skulle annars ge falsk varning.

### D5. `make migrate`
Tas bort (PO, fråga F). Målet vet inte vilka `-f`-filer driften använder.

## 3. Bortvalt
- **Handskrivet skript** via `docker exec` (PO:s förslag i D): fungerar, men varje ändring skrivs två gånger och databasen förblir omärkt. Alembic i imagen kostar två rader och når även den som bara har compose-filerna.
- **Uppgradera vid start:** tar bort steget, men ändrar databasen utan säkerhetskopia, och issuet förutsätter ett manuellt steg.
- **Ny kolumn och `DROP` av den gamla:** en resa som skrivs under tiden kan försvinna.
- **`DECIMAL` som sluttyp:** ger `Decimal` i koden och kräver ett beslut om antal decimaler.

## 4. Sömmar
Båda finns redan, ingen ny behövs:
1. **`alembic upgrade head` som process, sedan API:t och schemat** (`test_migrationer.py`). Samma kommando som driften kör. Nytt utgångsläge: en fryst SQL-fil med dagens omärkta schema och `FLOAT`-värden. Värdena läses genom API:t efteråt.
2. **HTTP mot riktig API-process** (`test_resor.py`): start 123456,7 och slut 123468,9 ger 12,2, och ett lägre slutvärde ger 400. Varningen läses ur processens logg (`ApiProcess.logg`).

Att imagen innehåller migrationerna syns inte i sviten. Det provas en gång mot byggd image, med `spikes/uppgradering.sh <gammal api-mapp> <ny api-mapp>`.

## 5. Dokument
- `README.md`: "DB/migration" blir ett kort uppgraderingsavsnitt
- `api/alembic/README.md`: skrivs om, är fel i dag
- `.claude/commands/deploy.md`, steg 1: kommandot ersätter kolumnjämförelsen och skriptmönstret. Steget kommer efter hämtningen av image men före `up -d`
- `CHANGELOG.md`: `Fixed` och uppgraderingssteget
- `Makefile`: `migrate` bort

## 6. Backlog
| Fynd | Vad händer |
|---|---|
| `issue-23.md`: alembic-README | **Åtgärdas**, raden stryks |
| `issue-23.md`: Makefilens port, `seed-admin`, `purge-trips` | Ligger kvar: andra mål i samma fil |
| `issue-23.md`: `HA_TOKEN` i README, `kj_create_trip` | Ligger kvar: annat avsnitt |
| `issue-18.md`: `list_trips` 500 senaste | Ligger kvar: `main.py`, men orörd funktion |
| `issue-15.md` | Inget berörs |

## 7. Paketet: ta varken #20 eller #21
- **#20:** bara `nan`/`inf` rör km-fälten. Resten är exportår, token och HA. Med `DOUBLE` går dessutom 1e308 att spara, så #20 behöver också bestämma en övre gräns. Skiss: 2 tickets (resor och mallar; export, token och HA). Alla exemplen ger fortfarande 500 (**kört**, utom HA:s negativa värde).
- **#21:** `pdf.py` och ett nytt typsnitt i imagen, inget gemensamt med #17. Skiss: 2 tickets.
- #17 ändrar sparade data i drift och bör gå att granska och backa för sig.

## 8. Tickets (2)
1. **En befintlig databas går att uppgradera med ett kommando.** Dockerfile, 001 och 002, dokumenten, `make migrate` och skriptet bort. Visas med dagens omärkta databas.
2. **Mätarställningar sparas exakt.** Modellen, 003, varningen vid start, marginalen och xfail bort, CHANGELOG. Blockeras av 1. Marginalen kan inte tas bort före typbytet.

## 9. Verifiering
`ci.yml` har inga `paths`-filter, så båda jobben gäller. `docker-publish.yml` körs bara på taggar.

- **api, CI:s kommandon**, i `api/`: `pip install -r requirements-dev.txt`, `../scripts/ci-smoke.sh`, `python -m pytest`, med env enligt `ci.yml`
- **api, sviten lokalt**, från roten: `NAMN=korjournal-issue17-test PYTHON=<venv>/bin/python scripts/test-api.sh`. Tog 5 minuter på en belastad dator, så kör den i bakgrunden
- **api, `ci-smoke.sh` lokalt**: blocket "CI-jobbet `api`" i `.team/issue-13/design.md`, med `P=korjournal-issue17-dev`
- **web**, från roten: `docker run --rm --memory 4g --name korjournal-issue17-web -v "$PWD/web:/src:ro" -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api node:20-alpine sh -c 'cp -r /src /app && cd /app && npm ci && npm run build'`
- **Uppgraderingen mot byggd image:** `.team/issue-17/spikes/uppgradering.sh <api-mapp från main> "$PWD/api"`
- **Inga gamla hänvisningar:** `git grep -n 'migrate-ha-vehicle-reg\|make migrate\|float_slack' -- ':!.team' ':!.scratch' ':!CHANGELOG.md' ':!RELEASE_NOTES*'` ska vara tom
