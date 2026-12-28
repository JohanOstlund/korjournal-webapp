# Risker, issue-14

S = sannolikhet, K = konsekvens (L/M/H). "Verifierat" = provat 2026-12-28 lokalt (Python 3.13; CI kör 3.12).

Säkerhetsrisker (repot är publikt) står inte här: se `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-14.md` på maskinen (S1-S10, S-Q1-S-Q5).

## Produktfel som testerna kommer att träffa

| # | Fel | S/K | Status | Hantering |
|---|---|---|---|---|
| P1 | `POST /auth/tokens` svarar alltid 500 (datetime kan inte serialiseras). Token sparas ändå. Kriteriet "API-token fungerar" går inte att uppfylla utan rättning. | H/H | Verifierat | Rätta här + test |
| P2 | MariaDB: mätarställningar lagras som FLOAT med 6 siffror. 123456.7 blir 123457.0. Avslutas en resa räknas sträckan från det avrundade startvärdet. SQLite visar det inte. | H/H | Verifierat (lagringen; sträckan följer av koden) | Test + Q2 |
| P3 | Alembic går inte att köra: `env.py` importerar modeller som inte finns (`Location`, `Template`) och fel `Base`. Punkt 5 faller direkt. | H/H | Verifierat (ImportError) | Rätta här + test |
| P4 | Tidszoner: offset kastas, väggtiden sparas (10:00+02:00 blir 10:00). Webben skickar UTC och tolkar svaret, så resor nära midnatt får UTC-datum i export; nyårsnatt hamnar i fel år. | H/M | Offset verifierad | Q3 |
| P5 | Blandat naiv/offset i `started_at`/`ended_at` ger 500. | L/L | Verifierat | Rätta (liten) eller xfail |
| P6 | `finish` godtar sluttid före starttid (create/update gör det inte). Slutmätare < start godtas överallt, sträckan blir tom. Negativ `distance_km` godtas. | M/H | Verifierat för finish | Q1 |
| P7 | `PUT /trips` behåller gammal `distance_km` om mätarvärden tas bort eller blir ogiltiga: sträckan stämmer inte med mätaren. | M/H | Läst | Q1 |
| P8 | Radera användare med resor, mallar, token eller inställningar ger 500. | H/M | Verifierat (resor) | Q4 |
| P9 | HA nere, tidsgräns eller svar som inte är JSON ger ohanterad 500. HA:s 401/404 skickas vidare som API:ts egen status (webben kan tolka 401 som utloggad). | M/M | 500 verifierad för nere | Q5 |
| P10 | CSV: värdet 0 skrivs som tomt (`or ""`). PDF-exporten utan `year` använder året då processen startade. CSV har inga summor. | L/L | Läst | Test av 0; resten Q6 |

## Risker i själva testsviten

| # | Risk | S/K | Hantering |
|---|---|---|---|
| T1 | Inloggningsgränsen 5/min ger 429 mitt i sviten, beroende på ordning och tempo. Verifierad. | H/M | Fixtur återställer gränsen mellan tester; ett eget test visar 429. Arkitektens söm |
| T2 | Miljövariabler läses vid import (HA_*, COOKIE_*, SECRET, DATABASE_URL). Utvecklarens `.env` eller HA_TOKEN kan styra testerna, eller nå ett riktigt HA. | M/H | conftest sätter/rensar allt före import; bas-URL bara 127.0.0.1 |
| T3 | Testerna töms mot fel databas (driftens MariaDB nås från den här maskinen). | L/H | Vägra köra om databasnamnet inte slutar på `_test`; lokalt engångscontainer utan fast port |
| T4 | Delad databas mellan tester: ordningsberoende, "en pågående resa per fordon" läcker mellan tester. | H/M | Tom databas per test (truncate), eller unik användare och regnr |
| T5 | HA-tidsgränserna (10 s och 60 s) är hårdkodade; force väntar 35 s. | H/M | Låtsas-HA på lokal port; `wait_seconds=0`; ett enda 10 s-test för poll; 60 s-gränsen testas inte (accepterad) |
| T6 | Klockberoende: `utcnow`-standardvärden, år i export. | M/L | Fasta datum i all testdata |
| T7 | SQLite döljer P2 och skiljer i versaler och främmande nycklar. | H/H | Bara MariaDB, samma major som drift (CI: `mariadb:11`; driftens version ej kontrollerad) |
| T8 | Tester låser fel beteende och blir gröna för evigt. | M/H | PO:s beslut: strikt xfail, aldrig fel som facit |
| T9 | PDF kontrolleras bara på status och storlek. | M/H | Extrahera text (`pypdf` som testberoende); kontrollera rader, månadssummor, total, å ä ö |
| T10 | #2 var (även) ett webbfel. API-testet visar att `finish` utan `purpose` behåller syftet, men fångar inte att webben börjar skicka fel syfte igen. | L/M | Accepterad: webbtester ingår inte |

## Punkt 5: vad bevisar något

"Databas före versions" måste vara fryst SQL (schemat utan `users.is_admin` och `ha_settings.vehicle_reg`) med några rader, inte skapad ur dagens modeller. Sömmen är kommandot `alembic upgrade head`, inte HTTP. Jämför sedan med `alembic.autogenerate.compare_metadata` och läs tillbaka raderna via API:t. Fällor: tabeller som inte skapas av någon migration (create_all vid start gör det), en databas där create_all redan lagt kolumnen (001 faller på dubblett), och ingen `alembic_version`. Alembic-mappen finns inte i Docker-imagen: testet bevisar inte att uppgradering går i drift.

## Frågor (rekommenderat svar, mottagare)

- Q1 -> po: Vad är ogiltigt? Rekommenderat: sluttid <= starttid och slutmätare < startmätare ger 400 i create, update och finish; lika mätare är giltigt (0 km); negativ `distance_km` ger 400; `PUT` utan mätarvärden och utan `distance_km` ger tom sträcka. Obs: skärpningen i finish får inte hindra att en resa går att avsluta från webben.
- Q2 -> po och arkitekt: P2? Rekommenderat: rätta. DOUBLE i modellerna plus migration 003, rad i CHANGELOG och deploysteg (ALTER för hand före deploy). Redan avrundade värden går inte att återskapa. Människan kör ALTER. Acceptansexempel: 123456.7 till 123468.9 ger 12.2 km även via start/finish.
- Q3 -> po: P4? Rekommenderat: API:t räknar om offset till UTC innan lagring (liten, ändrar inget för webben). Att export ska visa svensk tid och svenskt år blir eget issue med strikt xfail: 1 januari 00:30 svensk tid hör till det nya året.
- Q4 -> po: Radera användare med data? Rekommenderat: ingen kaskad (journaldata får inte försvinna); svara 409 med förklaring, eller bara issue + xfail. Borttagning av data beslutar människan.
- Q5 -> po: HA-fel? Rekommenderat: nere/tidsgräns/obegripligt svar ger 502/504 med klartext, liten rättning här. HA:s 401 får inte bli 401 från API:t.
- Q6 -> po: "Rätta summor" i CSV? Rekommenderat: CSV får ingen summarad; testet summerar kolumnen "Antal km" och jämför med facit och PDF:ens total. PDF-standardår: ofarligt, eget förslag.
- Q7 -> arkitekt: Testsöm? Rekommenderat: `TestClient` mot appen för allt (snabbt, publikt HTTP-gränssnitt), låtsas-HA som riktig HTTP-server i tråd, inga mockar av httpx, alembic som underprocess. Enda tillåtna interna greppet: återställa inloggningsgränsen (T1). Skapa användare via `/admin/users`, inte via modeller, så att #11 inte bryter sviten.
- Q8 -> arkitekt: `main_old.py` och `routes/auth.py` används inte av appen. Rekommenderat: testas inte, rörs inte (hör till #11).
