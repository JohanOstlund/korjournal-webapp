# Design issue-18: exporten i svensk tid

Radnummer avser `a39d3fd`. Sök på funktionsnamnet om raderna flyttat sig.

## Nuläge

- **In:** alla tider som klienter skickar är `UtcDateTime` (`api/app/main.py:356`, `to_naive_utc`). Tid med tidszon räknas om till UTC, tid utan tidszon antas vara UTC. Utelämnad tid blir `datetime.utcnow()`. Webben skickar UTC med `Z` (`web/app/page.tsx:68`).
- **Lagrat:** `DateTime` utan tidszon, alltid UTC. Det ändras inte.
- **Ut, CSV** (`export_csv`, `main.py:1127`): årets gränser är `datetime(year, 1, 1)` i UTC. Kolumnerna År och Datum läses direkt ur `started_at`.
- **Ut, PDF** (`export_pdf_endpoint`, `main.py:1171`): samma gränser och datum. Förvalt år är `Query(datetime.utcnow().year)`, som räknas ut en gång när modulen läses in.
- `api/app/pdf.py` räknar inga datum själv. Månad, månadssumma och period tas ur textfältet `datum`. Rätt `datum` in ger rätt månad, så **`pdf.py` ändras inte**.

## Beslut

Två små funktioner bredvid `to_naive_utc` i `main.py`, som båda exporterna använder:

- lagrad UTC-tid till svensk tid
- år till start och slut i naiv UTC: midnatt 1 januari svensk tid, via `to_naive_utc`

Zonen är en konstant på modulnivå, `ZoneInfo("Europe/Stockholm")` ur standardbiblioteket. Saknas tidszonsdata startar API:t inte alls, i stället för att exportera fel.

I exporterna: filtrera med årsgränserna, skriv År och Datum ur den svenska tiden. PDF:ens `year` blir `Query(None)`, och saknas det räknas året i svensk tid vid anropet. CSV utan år ger fortfarande alla resor.

### Alternativ som valdes bort

| Alternativ | Varför inte |
|---|---|
| `CONVERT_TZ` i databasen | Kräver tidszonstabeller i MariaDB och skrivs olika i MariaDB, PostgreSQL och SQLite, som alla stöds |
| `TZ=Europe/Stockholm` i containern | Påverkar loggar och all tidshantering, och beror på hur containern startas |
| Spara svensk tid | Databasändring, och timmen vid vintertid blir tvetydig |
| Tidszon per användare eller miljövariabel | Ingen har bett om det. Journalen är svensk |
| Slå ihop frågorna i CSV och PDF, eller egen modul | Större diff utan nytta för kraven. Uppdelningen hör till #11 |

Ingen ADR: beslutet är lokalt och lätt att ändra.

## Tidszonsdata i imagen

`python:3.12-slim` har `/usr/share/zoneinfo/Europe/Stockholm`. Provat 2026-12-29 i basimagen och i de två API-images som finns lokalt: rätt omräkning vid nyår och 1 juli. **Inget nytt beroende.** Paketet `tzdata` från PyPI valdes bort, eftersom det bara behövs om basimagen byts mot en utan data, och då syns det direkt vid start.

CI kör på Ubuntu och bevisar inte imagen. Prova en gång på commiten som granskas:

```bash
docker build -t korjournal-issue18-api ./api
docker run --rm --name korjournal-issue18-tz --network none --memory 512m korjournal-issue18-api \
  python -c 'from zoneinfo import ZoneInfo; print(ZoneInfo("Europe/Stockholm"))'
docker image rm korjournal-issue18-api
```

## Sömmar

En, befintlig: **HTTP mot den riktiga API-processen**, i `api/tests/test_export.py`. Skapa resor med `POST /trips`, läs CSV och PDF-text. Inget test importerar `app`.

| Vad | Hur |
|---|---|
| Nyår | `test_resa_strax_efter_nyar_svensk_tid_hor_till_det_nya_aret` finns. Ta bort xfail-märket och kontrollera även att resan saknas i 2024. PDF svarar 404 för ett år utan resor, så 2024 behöver en egen resa |
| Årets sista timme | `2025-12-31T23:30:00Z` hör till 2026, inte 2025 |
| Sommartid | `2025-07-01T00:30:00+02:00` får datum 2025-07-01 |
| Månadssumma i PDF | resa `2025-07-01T00:30:00+02:00` räknas i `Månadssumma 2025-07`, inte i 2025-06 |
| `year=1` | CSV 200 med bara rubrikraden, PDF 404 |
| Förvalt år | se nedan |

**Förvalt år utan att vrida på klockan:** ett test som bara exporterar utan `year` är grönt redan i dag, eftersom processen startar samma år. `/openapi.json` visar felet: `year` för PDF har i dag `"default": 2026` (mätt), och efter ändringen inget förval. Det är rött före och grönt efter, över HTTP. Lägg till ett anrop utan `year` med en resa i dag som visar att årets journal kommer. Läs svenskt år i testet, inte UTC-år. `libfaketime` eller en inställbar klocka behövs inte.

**Svenskt år, inte UTC-år, i förvalet:** testerna ovan skiljer inte de två åt, eftersom de bara skiljer sig den första timmen på nyårsdagen. Förvalet ska därför räknas med samma hjälpare som datumen: `<hjälparen>(datetime.utcnow()).year`. Omräkningen bevisas av nyårstestet över HTTP, och granskaren läser att förvalet använder den. Hjälparen tar tiden som argument, så den går att anropa med en fast tid. Ingen extra funktion och inget enhetstest rekommenderas: ett enhetstest av hjälparen upprepar nyårstestet och visar ändå inte att förvalet använder den. Kräver testaren det, kör det i en egen process med `ren_miljo` ur `conftest.py`, så att sviten fortfarande inte importerar `app`. Priset är att #11 då måste följa med funktionens plats.

`test_resor.py:206` är också strikt xfail men gäller avrundade mätarställningar (#17). Den ska vara kvar. Efter sprinten är 1 test xfail i stället för 3.

## Kända kanter

- **Gamla exporter kan skilja sig från nya** för resor nära midnatt. Det är meningen och ska stå i CHANGELOG.
- **Resor sparade före rättningen av tider med tidszon** (`[Unreleased]` i CHANGELOG) kan ligga i lokal tid om en egen automation skickade tidszon. De förskjuts 1-2 timmar i exporten och kan få fel dag om de startade sent på kvällen. Webben och HA-knappen skickar ingen lokal tid. Antagande: inga sådana finns.
- **`year=1` ger inget nytt 500** (PO:s beslut). Midnatt 1 januari år 1 svensk tid ligger före det tidigaste datum Python kan räkna med. Hjälparen för årsgränser klämmer därför starten till `datetime.min`. CSV ger 200 med bara rubrikraden och PDF 404, som i dag. År 0 och 9999 beter sig som förut och hör till #20.

## Utanför sprinten

**Sidan Milersättning (`web/app/reseavdrag/page.tsx`) har samma fel i egen kod.** Rad 185 läser UTC-tiden som om den vore lokal, så årsfiltret blir UTC-år. Rad 194 räknar resdagar på UTC-datum. Efter sprinten kan sidan och dess egna exportlänkar skilja sig åt för en resa nära nyår. `web/app/page.tsx:41` har redan en funktion som läser tiden rätt. Rättningen är några rader, men kräver webbläsarprov och ny web-image, och issuet gäller exporten. Rekommendation: eget issue.

`api/app/main_old.py` används inte och rörs inte.

## Backloggen

Sökt i `docs/backlog/` efter export, `main.py`, `pdf.py`, tid och år. Inget fynd gäller exporten eller API:t.

- *Konsolfelet React #418 ... senare år än den byggdes* (`docs/backlog/issue-15.md`) liknar förvalt år men sitter i webben. Rörs inte, raden står kvar.
- Övriga rader gäller inloggning, redigering av resa, Node, `sharp` och webbtest i CI. Berörs inte.

Öppna issues i samma område: #20 (`year` utanför gränserna) och #21 (lång text i PDF) rörs inte.

## Storlek och uppdelning

**En ticket.** `main.py` (två hjälpare, två exportfunktioner), `test_export.py`, README och CHANGELOG. Att dela CSV och PDF ger två halva rättningar med samma hjälpare.

Dokument i ticketen:
- README, avsnittet Export: år och datum följer svensk tid, PDF utan `year` ger innevarande år.
- README, Felsökning: raden "PDF kräver year" stämmer inte (förvalet finns redan) och tas bort.
- CHANGELOG under `[Unreleased]`: `Fixed`, och en rad i `Notes` om att gamla exporter kan skilja sig.

Releasenivå: patch. Bara API-imagen påverkas. Ingen databasändring.

**Paketkandidat #23: nej.** Den rör README om HA, token och resor samt `IMPROVEMENTS.md`, inte exportkoden, så granskaren läser den som en andra ändring. Storlek och releasenivå hade inte hindrat. De två exportraderna i README ovan tas här, eftersom beteendet de beskriver ändras här. Till #23 när den görs: `scripts/populate_trips.sh` skickar samma okända fält som README-exemplet.

## Verifiering

`.github/workflows/ci.yml` har inga `paths`: **båda jobben körs på varje PR**, även för en dokumentrad. `docker-publish.yml` körs bara på taggar. Kör från repots rot.

**Jobbet `api`, steget Testsviten** (CI: `python -m pytest` i `api/`). Baslinje 2026-12-29: 153 gröna, 3 xfail, 2 min 55 s.

```bash
V=~/.cache/korjournal-issue18/venv      # finns redan
[ -d $V ] || { python3 -m venv $V && $V/bin/pip install -r api/requirements-dev.txt; }
NAMN=korjournal-issue18-test PYTHON=$V/bin/python scripts/test-api.sh          # allt
NAMN=korjournal-issue18-test PYTHON=$V/bin/python scripts/test-api.sh -k export  # medan du bygger
```

**Jobbet `api`, steget röktest** (CI: `../scripts/ci-smoke.sh` i `api/`). Provat, grönt. Kör som skript, `trap` städar:

```bash
P=korjournal-issue18
trap 'docker stop $P-smoke $P-db 2>/dev/null; docker network rm $P-ci' EXIT
docker network create $P-ci
docker run -d --rm --name $P-db --network $P-ci --memory 1g --tmpfs /var/lib/mysql \
  -e MARIADB_ROOT_PASSWORD=ci -e MARIADB_DATABASE=korjournal mariadb:11
until docker exec $P-db healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1; do sleep 2; done
timeout 600 docker run --rm --name $P-smoke --network $P-ci --memory 4g -v "$PWD:/src:ro" \
  -e DATABASE_URL="mysql+pymysql://root:ci@$P-db:3306/korjournal?charset=utf8mb4" \
  -e SECRET_KEY=bara-for-ci-0123456789012345678901234567890123456789012345678901234567890 \
  -e ADMIN_USERNAME=admin -e ADMIN_PASSWORD=Bara-for-ci-123 python:3.12 bash -c \
  'cp -r /src/api /src/scripts /tmp/ && cd /tmp/api && pip install -q -r requirements-dev.txt && ../scripts/ci-smoke.sh'
```

**Jobbet `web`** (CI: `npm ci` och `npm run build` i `web/`, Node 20; bygget är också typkontrollen). Kommandot kommer från issue-13 och är inte kört i den här sprinten:

```bash
trap 'docker stop korjournal-issue18-web 2>/dev/null' EXIT
timeout 600 docker run --rm --name korjournal-issue18-web --memory 4g -v "$PWD/web:/src:ro" \
  -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api node:20-alpine sh -c \
  'cp -r /src /w && cd /w && rm -rf node_modules .next && npm ci && npm run build'
```

Repot har ingen lint. Appen startas inte för hand: testsviten kör den riktiga API-processen.
