# Risker, sprint issue-18 (grillning, runda 1)

S = sannolikhet, K = konsekvens (L/M/H). Exporten är deklarationsunderlag, så fel datum, år eller summa är H.

| # | Risk | S | K | Hantering |
|---|---|---|---|---|
| R1 | Urvalet på år använder fortfarande UTC-gränser, fast datumkolumnen räknas om (eller tvärtom). Resan hamnar i fel års fil eller försvinner ur båda. | M | H | Test: resor på båda sidor om lokal midnatt vid nyår, båda åren exporteras, CSV och PDF. Kontroll av Datum, År och summa. Dagens xfail prövar bara att datumet finns i 2025. |
| R2 | Fast förskjutning (+1 h eller +2 h) eller maskinens lokala tid i stället för `Europe/Stockholm`. Grönt på en svensk utvecklardator, fel i containern (UTC). | M | H | Test: vinter och sommar, strax före och efter lokal midnatt, och omställningsdygnen. API-processen körs med en annan `TZ` än den svenska. |
| R3 | Månadsgrupp och månadssumma i PDF följer UTC. | M | H | Test: resa 1 juli 00:30 och 1 mars 00:30 ger månadssumma i juli respektive mars, total oförändrad. |
| R4 | Förvalt år: låses vid start (dagens fel), eller räknas per anrop men i UTC (fel 00:00-01:00 nyårsnatten). Går inte att se med riktig klocka. | M | M | Test med fast klocka (2030-12-31 23:30 UTC, ska ge 2031). Prövat 2026-12-29: ger i dag `korjournal_2030.pdf`. `/openapi.json` ensam räcker inte, den godkänner `utcnow().year` per anrop. |
| R5 | Tidszonsdata saknas i imagen. `python:3.12-slim` har den i dag (prövat), taggen är rörlig. | L | M | Zonen läses vid modulstart, så API:t startar inte utan den. Engångsprovet mot byggd image i `design.md`, på granskad commit. Inget nytt beroende. |
| R6 | Sparade tider är inte alla UTC (webben före 2025-09-23, automationer med naiv lokal tid, eller med tidszon före rättningen i `[Unreleased]`). Omräkningen flyttar då en sen kvällsresa till nästa dag. | L | M | Accepteras som antagande, se F4. Går bara att kontrollera mot driftens data. |
| R7 | Sidan Reseavdrag tolkar API:ts tider utan zon som lokal tid, så dess år, dagar och summa följer UTC. Efter rättningen kan sidan och exporten därifrån visa olika resor. | M (bara nyårsnatten för år, varje natt för dagar) | H | Se F1. |
| R8 | År vid kalenderns gränser ger nya 500-fel när tider eller årsgränser räknas om. `year=0` och 9999 ger 500 redan före ändringen. | L | L | `year=1` kläms och testas. Övrigt hör till #20. |
| R9 | Rättningen rör lagring eller `GET /trips` och ändrar det webben får. | L | H | Befintliga tester för UTC-lagring och överlapp körs oförändrade. Ingen databasändring. |
| R10 | Tidigare hämtade exporter skiljer sig från nya, utan förklaring. | M | L | CHANGELOG och en rad i README om svensk tid. |

## Täckt efter ticket 01 (`a6170a4`)

R1-R4 och R9 av sviten. R5 av utvecklarens engångsprov av imagen. R8 (`year=1`) kläms enligt PO och testas. R10 i CHANGELOG och README. R7 är inte åtgärdad (utanför sprinten). R11 (resa sent 9999-12-31 gav 500 i CSV utan år, S L, K L) rättad i `70dd36d` och testad.

Kvar efter merge: R6 (antagande, stäm av en ny export mot en tidigare efter driftsättningen) och R7 (sidan och exporten skiljer sig för resor 00:00-01:00 den 1 januari).

## Befintlig täckning (före sprinten)

- `test_export.py`: rätt resor, summor, å ä ö, noll, filter. Alla tider ligger mitt på dagen, så ingen dag-, månads- eller årsgräns prövas.
- Svensk tid: en strikt xfail (`xfail_strict = true`), parametriserad för CSV och PDF, bara vinter och bara "finns i 2025".
- Förvalt år, CSV utan år, filnamn och År-kolumnen vid gräns: inga tester.
- `ren_miljo` ärver inte `TZ`, så API-processen följer maskinens `/etc/localtime`: olika lokalt och i CI. MariaDB-containern kör UTC.
- Webben har inga tester (R7 prövas med bygge och eventuellt ett eget prov).

## Sömmar

Godkänd: HTTP mot riktig API-process (`scripts/test-api.sh`, `test_export.py`) för R1-R4 och R8. Acceptanstesterna sätter dessutom:

- `TZ=UTC` för API-processen i `ren_miljo`, så att en lösning med maskinens lokala tid blir röd även på en svensk dator.
- För R4 en extra API-process med en `sitecustomize.py` i testträdet (via `PYTHONPATH`) som byter `datetime.datetime` mot fast `now`/`utcnow`. `date.today()` och `time.time()` styrs inte.

R5 kräver byggd image. R7 ligger utanför Python-sviten.

## Frågor

- **F1 (po):** Ingår sidan Reseavdrags årsurval och dagräkning? Rekommendation: ja. Det är samma deklarationsunderlag, och rättningen är att tolka tiden som UTC (huvudsidan gör redan det) och bestämma år och dag i svensk tid.
- **F2 (po):** Kriterier saknas. Rekommendation, lägg till:
  - Given en resa som startar 2024-12-31 23:30 svensk tid, then finns den i 2024 med det datumet och inte i 2025.
  - Given en resa 2025-07-01 00:30 svensk tid med 7 km, then står den i PDF:ens månadssumma för 2025-07, inte 2025-06.
  - Given 2025-06-30 23:30 svensk tid, then 2025-06-30.
  - Kolumnen År följer svensk tid, och CSV utan år visar svenska datum.
  - Given klockan är 2025-12-31 23:30 UTC (00:30 i Sverige), when PDF hämtas utan år, then gäller 2026, utan omstart av API:t.
- **F3, avgjord:** fast klocka via `sitecustomize.py`, ingen produktionskod.
- **F4 (po):** Äldre resor som sparats med lokal tid? Rekommendation: antagande att alla sparade tider är UTC, inga data ändras, människan bekräftar.
- **F5, avgjord:** `Europe/Stockholm` fast i koden, inget nytt beroende.
- **F6 (po):** Ska `year=1` (nytt 500) rättas här? Rekommendation: nej, anteckna i #20.
- **F7 (po):** #23 i paketet? Rekommendation: nej. Den överlappar inte acceptanskriterierna; skriv bara raden om svensk tid i exporten här.
