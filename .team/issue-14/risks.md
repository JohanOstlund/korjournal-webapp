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

## Beslut och läge efter uppdelningen

Frågorna Q1-Q8 är besvarade i `dialog.md`, spec och `design.md`.

| Risk | Hantering nu |
|---|---|
| P1, P3, P5, P6, P7, P8, P9, P10 (värdet 0) | Rättas och testas, ticket 01-05 |
| P2 | Strikt xfail och förslag, ingen kolumnändring |
| P4 | Offset räknas om till UTC (ticket 01); svensk tid i export är strikt xfail (ticket 03) |
| P10 (PDF utan år) | Förslag |
| T1, T4 | Löst i designen: egen klientadress per testklient, ny användare och nytt regnr per test |
| T2, T3 | Ren miljö per API-process, egen slumpad databas (`design.md`) |
| Punkt 5 | Jämförelsen görs i `information_schema`, inte med `compare_metadata` |

## Ny risk ur besluten

| # | Risk | S/K | Hantering |
|---|---|---|---|
| P11 | P2 orättad plus ny 400 i finish: startvärdet läses tillbaka avrundat (123456,7 blir 123457), så en kort resa med slut 123456,9 avvisas och kan inte avslutas med rätt värde. | M/H | Kriterium och test i ticket 01 |

## Efter ticket 01 (testat på 1e6c2ee)

Täckt av sviten: P5, P6, P7, P11, offsetdelen av P4, T1-T4, T7, T8. P2 är strikt xfail.

Kvar efter utforskningen (stoppar inte ticketen):

| # | Iakttagelse | S/K | Förslag |
|---|---|---|---|
| R1 | `nan`/`inf` i mätarställning eller sträcka, och år 1 med offset, ger 500. | L/L | Förslag till backloggen |
| R2 | En klient som skickar lokal tid utan tidszon som `started_at` och avslutar utan `ended_at` får nu 400 för korta resor (lokal tid ligger före UTC). Webben skickar ingen tid. | L/M | Nämn i rapporten till människan |
| R3 | Marginalen för avrundning gäller bara finish. `PUT` på en pågående resa med slut 123456,9 mot sparad start 123457 ger 400. | L/L | Försvinner när P2 rättas |

## Efter ticket 02 (testat på 47f7def)

Täckt av sviten: P1, P8, behörighetskriterierna i specen.

| # | Iakttagelse | S/K | Förslag |
|---|---|---|---|
| R4 | `POST /auth/tokens` ger 500 för orimligt stort `expires_days` och för `name` över 100 tecken. | L/L | Förslag till backloggen, ihop med R1 |

## Efter ticket 03 (testat på 3965206)

Täckt av sviten: exportkriterierna, P10 (värdet 0). Svensk tid är strikt xfail.

| # | Iakttagelse | S/K | Förslag |
|---|---|---|---|
| R5 | Ett mycket långt syfte (provat 6000 tecken) eller en lång adress (3000) ger 500 för hela årets PDF; raden får inte plats på en sida. CSV fungerar. Fanns före ticketen. | L/M | Förslag till backloggen |
| R6 | Tecken utanför PDF-typsnittet (Ł, ź, emoji) blir svarta rutor. å, ä, ö är rätt. | L/L | Förslag |
| R7 | `year` utanför 1-9998 ger 500. | L/L | Ihop med R1/R4 |

## Efter ticket 04 (testat på 4721673)

Täckt av sviten: kriterierna för Home Assistant, P9. Force-anropets 60 s-gräns provas inte (accepterat).

| # | Iakttagelse | S/K | Förslag |
|---|---|---|---|
| R8 | En HA-token med tecken utanför ASCII ger 500. Ett negativt värde från HA godtas. Fanns före ticketen. | L/L | Ihop med R1 |
