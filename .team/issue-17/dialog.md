# Dialog issue-17

## Grillning runda 1 (PO)

### Beslutsträd
Problem: den vars bil gått över 10 000 mil får fel mätarställning (och upp till 0,5 km fel sträcka) i underlaget till reseavdraget.
Utfall: det som matas in läses tillbaka oförändrat, även redan sparade värden, och driften kan uppgradera utan att förlora eller förvanska något.

- A. Vilka värden måste bli exakta (vilka kolumner)?
  - B. Vad händer med redan sparade värden?
    - C. Vad händer med redan sparade sträckor?
- D. Hur får driften på ändringen (vilka databaser, vilket verktyg)?
  - E. Vad händer om ny API-image körs mot en omigrerad databas (beror på D och borttagen `float_slack`)?
  - F. `make migrate` och dokumenten (beror på D)
- G. Paket med #20/#21

### Mätt (mariadb:11, kastbar container)
| sparat FLOAT, läst | `ALTER ... DOUBLE` direkt | via `DECIMAL(12,2)` till `DOUBLE` |
|---|---|---|
| 12.2 | 12.199999809265137 | 12.2 |
| 99999.9 | 99999.8984375 | 99999.9 |
| 123457 | 123456.703125 | 123456.7 |

- Ett rakt typbyte, som issuet föreslår, förvanskar alla befintliga decimalvärden, även under 100 000 km.
- Issuets "redan avrundade värden kan inte återskapas" stämmer inte för mätarställningar: FLOAT har kvar decimalen, det är utläsningen som visar sex siffror.
- `DECIMAL(12,2)` räcker inte generellt: över 131 072 km är FLOAT-steget för grovt för två decimaler. Kortaste decimaltal som ger samma FLOAT, eller en decimal, klarar det.

### Front
| # | Fråga | Rekommenderat svar | Till |
|---|---|---|---|
| A | Vilka kolumner? | De fem km-kolumnerna: resans start, slut och sträcka, `odometer_snapshots.value_km`, mallens standardsträcka. Inte `places.lat/lon`. | po (avgjort) |
| B | Befintliga värden? | Uppgraderingen ska ge det inmatade värdet tillbaka, aldrig binärt skräp. Metoden väljer arkitekten; förslag: kortaste decimaltal med samma FLOAT-värde. Antagande: inget verkligt värde har fler än sju signifikanta siffror. | po (mål), architect (metod), tester (bevis) |
| C | Redan sparade `distance_km` som räknats på avrundat start- eller slutvärde? | Rör inte värdet utöver B. Journalen skrivs inte om tyst, och en sträcka kan vara inmatad för hand. Antagande för människan. | po (avgjort, antagande) |
| D | Vilka databaser och vilket verktyg? | Bara MariaDB/MySQL behöver steget (verifiera att PostgreSQL och SQLite redan är dubbel precision). Ett idempotent skript mot API-containern, som `migrate-ha-vehicle-reg.sh`, plus migration 003 för schemalikheten. Människan kör det, efter säkerhetskopia. | architect |
| E | Ny image mot omigrerad databas? | Steget körs före ny image, dokumenterat i README, CHANGELOG och `/deploy`. Ingen automatisk ALTER vid start. Behövs en varning i loggen vid start? Förslag: nej, om inte arkitekten ser att det är billigt. | architect |
| F | `make migrate`? | Ta bort målet och rätta alembic-README:n (rad i `docs/backlog/issue-23.md` stryks). | po (avgjort) |
| T | Vilka risker ska bevisas? | Mot riktig MariaDB: gammal databas med FLOAT-värden under och över 100 000 och 131 072 km, uppgradering två gånger, alla rader kvar, värden oförändrade mot inmatat. Avbruten körning går att köra om. | tester |

### Paket
Rekommendation: ta inget.
- #21 rör PDF-layout och typsnitt, en annan del av koden. Faller på första villkoret.
- #20 delar `api/app/main.py` och några km-fält, men är indatavalidering (export-år, token, HA), inte lagring. Granskaren skulle läsa två ändringar, och #17 har ett datasteg som förtjänar hela granskningen.
- Alla tre blir dessutom cirka 6 tickets.

Tickets för #17: 2. (1) Skelettet: km-kolumnerna i `DOUBLE`, uppgraderingssteget som återställer värdena, migration 003, dokument och `make migrate`. (2) `float_slack` bort.
#20 uppskattas till 1-2, #21 till 2.

## Facilitator: paketbeslut

#20 och #21 tas inte med (PO och arkitekten överens). #21 är en annan del av koden (`pdf.py`, typsnitt). #20 är indatavalidering och rör bara delvis samma fält. Alla tre blir cirka sex tickets. Raden `paket=` är borttagen ur registreringen.

## Grillning runda 2 (PO): beslut, fronten tom
| Fråga | Beslut |
|---|---|
| Uppgradering ur API-imagen i stället för skript | Ja (ADR 0001). Ersätter mitt förslag i D. |
| Visningen och sparade sträckor | Sträckor räknas inte om. Antagande och CHANGELOG. Visningen ändras bara enligt återställningsregeln. |
| Ny image mot FLOAT-databas | Testarens förslag: en loggvarning med kommandot. Ingen ALTER, ingen startvägran. Arkitektens invändning (ingen läser loggen) stämmer delvis, men utan varning finns inget spår alls, och kostnaden är liten. |
| Återställningsregel | Testarens kriterium: under 100 000 läses allt exakt som före; från 100 000 avrundas till en decimal. |
| Tickets | Arkitektens två, i den ordningen. |

Arkitektens 003 (sju siffror överallt) och kriteriet är **oförenliga**: 12345,67 visas i dag som 12345,7 och blir 12345,67. Jag väljer kriteriet. Vinsten med sju siffror är en andra decimal som ingen mätare antas ge, priset är att redan redovisade siffror ändras. Bortvalt: sju siffror.
Följd för 003: mellansteget via `DECIMAL` behålls, avrundningen blir sex siffror under 100 000 och `ROUND(x, 1)` därifrån. Metoden äger arkitekten; "läses som före" är facit (se upp med exakta halvor, där `ROUND` och FLOAT-visningen kan avrunda olika).

## Facilitator: förfiningen, runda 3

- architect → po (uppgradering ur imagen), po: ja. po → architect (003 och varning vid start), architect: justerat (e80b442).
- tester: sömmarna godkända (3ca7049). Loggvarningen: testaren drog tillbaka sitt förslag, PO:s beslut (varning, specen kriterium 8) står.
- tester → architect: 12345,67 blir 12345,67 enligt testarens körning av 003, mot D2 och specens tabell. architect kör om. Värdetabellen i ticket 02 väntar på svaret.
- tester → architect (risk): 001/002 mot en tom SQLite-fil ser lyckat ut. Skickad till architect.

## Facilitator: ticket 01

- developer → po/architect: SQLite med bara `docker-compose.yml` har ingen namngiven volym, så README har ett undantag (`exec` i den startade containern). architect: duger, ADR 0001 justerad (4a403b6).
- architect → developer: SQLite-kopian för grundfilen saknas i README:s undantag, tas i ticket 02.
- architect → po: låg rad i backloggen om namngiven volym i `docker-compose.yml`, tas vid avslutet.
- reviewer: 2 STOPP (release.md har fel ordning; README:s SQLite-undantag fungerar inte före 001) och 3 förslag. Till developer, varv 1.
- tester: ticket 01 håller mot kriterierna (197 gröna, 1 xfail). Två dokumentfynd (återläsning i icke-tom databas, citerat värde i .env). Till developer i samma varv.
- tester (incident): första smoke-körningen gick mot port 8080, alltså driftens API: GET /health, GET /auth/me och ett nekat POST /auth/login som admin med CI-lösenordet, cirka kl. 10:27. Inga data ändrades. Kör smoke med ledig PORT. Tas med i rapporten.

## PO: demo av ticket 01
Godkänd, `klar`. Kriterierna mot testarens körning (197 gröna, 1 xfail för 02) och byggd image i utvecklarens körning; `Dokument:`-raden stämmer och har redan `release.md`. Lärdomar in i ticket 02 och specen: 003 följer 001/002, eget test från 100 000, datum i kopiornas filnamn. `ADMIN_*` i röktestet till backloggen (fanns före diffen, rör inte uppgraderingen).

## Facilitator: ticket 02

- tester: inga fel (219 gröna, eget prov med gamla data och avbrott). reviewer: inga STOPP. architect: ingen designglidning, två namnförslag, skickade till developer.
- reviewer → po: HA-värdet sparas oavrundat, FLOAT dolde extra decimaler. po: rättas i sprinten, avrunda till en decimal vid hämtningen (kriterium 11 i ticket 02, fad35d1). Test av tester, rättning av developer.

## Facilitator: avslut

- po: ticket 02 klar (aa21655), backlogg, `release:major`.
- architect och tester: merge utan människan nej (datamigrering, manuellt steg). Inga öppna fynd på hög eller medel. Risk U12 (inte provad mot driftens MariaDB) står i rapporten.
- Retro. developer: fasta containernamn och portar bromsade; röda tester före bygget hjälpte. tester: metoden ändrades under mätningen; provisorisk lösning och gamla API:ts data hjälpte. architect: samma regelbyte bromsade; spiken före specen hjälpte. po: vad FLOAT dolde kartlades inte från början; mätning i första rundan hjälpte.
- Inga förbättringar av miljön byggs; porten i `ci-smoke.sh` står i backloggen.
