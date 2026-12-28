# Risker, sprint issue-18 (grillning, runda 1)

S = sannolikhet, K = konsekvens (L/M/H). Exporten är deklarationsunderlag, så fel datum, år eller summa är H.

| # | Risk | S | K | Hantering |
|---|---|---|---|---|
| R1 | Urvalet på år använder fortfarande UTC-gränser, fast datumkolumnen räknas om (eller tvärtom). Resan hamnar i fel års fil eller försvinner ur båda. | M | H | Test: resor på båda sidor om lokal midnatt vid nyår, båda åren exporteras, CSV och PDF. Kontroll av Datum, År och summa. Dagens xfail prövar bara att datumet finns i 2025. |
| R2 | Fast förskjutning (+1 h eller +2 h) eller maskinens lokala tid i stället för `Europe/Stockholm`. Grönt på en svensk utvecklardator, fel i containern (UTC). | M | H | Test: vinter och sommar, strax före och efter lokal midnatt, och omställningsdygnen. API-processen körs med en annan `TZ` än den svenska. |
| R3 | Månadsgrupp och månadssumma i PDF följer UTC. | M | H | Test: resa 1 juli 00:30 och 1 mars 00:30 ger månadssumma i juli respektive mars, total oförändrad. |
| R4 | Förvalt år: låses vid start (dagens fel), eller räknas per anrop men i UTC (fel 00:00-01:00 nyårsnatten). Går inte att se med riktig klocka. | M | M | Test med styrd klocka i API-processen, se fråga F3. CSV utan år ger alla år och har inget förval. |
| R5 | Tidszonsdata saknas i imagen, så att exporten ger 500 i drift. `python:3.12-slim` (Debian 13) har den i dag, prövat 2026-12-29; taggen är rörlig. | L | H | Provkörning av byggd image före klart. Låst `tzdata` i requirements som reserv (arkitekten). |
| R6 | Sparade tider är inte alla UTC (webben före 2025-09-23, egna automationer med naiv lokal tid). Omräkningen flyttar då en sen kvällsresa till nästa dag. | L | M | Accepteras som antagande, se F4. Går bara att kontrollera mot driftens data. |
| R7 | Sidan Reseavdrag tolkar API:ts tider utan zon som lokal tid, så dess år, dagar och summa följer UTC. Efter rättningen kan sidan och exporten därifrån visa olika resor. | M (bara nyårsnatten för år, varje natt för dagar) | H | Se F1. |
| R8 | År vid gränsen (1, 9999) ger nya 500-fel när gränsen räknas om till UTC (år 1 fungerar i CSV i dag). `year=0` betyder alla år i CSV och 500 i PDF. | L | L | Ett test att CSV för år 1 inte blir sämre. Övrigt hör till #20. |
| R9 | Rättningen rör lagring eller `GET /trips` och ändrar det webben får. | L | H | Befintliga tester för UTC-lagring och överlapp körs oförändrade. Ingen databasändring. |
| R10 | Tidigare hämtade exporter skiljer sig från nya, utan förklaring. | M | L | CHANGELOG och en rad i README om svensk tid. |

## Befintlig täckning

- `test_export.py`: rätt resor, summor, å ä ö, noll, filter. Alla tider ligger mitt på dagen, så ingen dag-, månads- eller årsgräns prövas.
- Svensk tid: en strikt xfail (`xfail_strict = true`), parametriserad för CSV och PDF, bara vinter och bara "finns i 2025".
- Förvalt år, CSV utan år, filnamn och År-kolumnen vid gräns: inga tester.
- `ren_miljo` ärver inte `TZ`, så API-processen följer maskinens `/etc/localtime`: olika lokalt och i CI. MariaDB-containern kör UTC.
- Webben har inga tester (R7 prövas med bygge och eventuellt ett eget prov).

## Sömmar

HTTP mot riktig API-process (`scripts/test-api.sh`) räcker för R1, R2, R3 och R8. R4 kräver en styrd klocka. R5 kräver byggd image. R7 ligger utanför Python-sviten.

## Frågor

- **F1 (po):** Ingår sidan Reseavdrags årsurval och dagräkning? Rekommendation: ja. Det är samma deklarationsunderlag, och rättningen är att tolka tiden som UTC (huvudsidan gör redan det) och bestämma år och dag i svensk tid.
- **F2 (po):** Kriterier saknas. Rekommendation, lägg till:
  - Given en resa som startar 2024-12-31 23:30 svensk tid, then finns den i 2024 med det datumet och inte i 2025.
  - Given en resa 2025-07-01 00:30 svensk tid med 7 km, then står den i PDF:ens månadssumma för 2025-07, inte 2025-06.
  - Given 2025-06-30 23:30 svensk tid, then 2025-06-30.
  - Kolumnen År följer svensk tid, och CSV utan år visar svenska datum.
  - Given klockan är 2025-12-31 23:30 UTC (00:30 i Sverige), when PDF hämtas utan år, then gäller 2026, utan omstart av API:t.
- **F3 (arkitekt):** Hur styrs klockan? Rekommendation: en testfil (`sitecustomize.py`) som via `PYTHONPATH` i den extra API-processen byter ut `datetime.datetime` mot en klass med fast `now`/`utcnow` innan appen importeras. Ingen produktionskod för testets skull, inget nytt paket. Förutsätter att nuet läses via `datetime`-klassen; annat sätt (t.ex. `time.time`) måste testaren få veta.
- **F4 (po):** Äldre resor som sparats med lokal tid? Rekommendation: antagande att alla sparade tider är UTC, inga data ändras, människan bekräftar.
- **F5 (arkitekt):** Sätts tidszonen i koden eller med en miljövariabel? Rekommendation: fast `Europe/Stockholm` i koden, inget nytt att konfigurera, och `tzdata` låst i requirements.
- **F6 (po):** Ska `year` utanför ett rimligt intervall avvisas? Rekommendation: nej, hör till #20. Ingen försämring får införas.
- **F7 (po):** #23 i paketet? Rekommendation: nej. Den överlappar inte acceptanskriterierna; skriv bara raden om svensk tid i exporten här.
