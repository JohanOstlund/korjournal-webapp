# Riskanalys issue #17 (med #20, #21)

S = sannolikhet, K = konsekvens (L/M/H).

## Mätt 2026-12-29 (mariadb:11, engångscontainer)

| Skrivet värde | FLOAT visar i dag | Efter rakt `MODIFY ... DOUBLE` | Via `CAST(CAST(v AS CHAR) AS DOUBLE)` |
|---|---|---|---|
| 12.2 | 12.2 | 12.199999809265137 | 12.2 |
| 99999.9 | 99999.9 | 99999.8984375 | 99999.9 |
| 123456.7 | 123457 | 123456.703125 | 123457 |

- Ett rakt typbyte ändrar nästan alla sparade decimalvärden, i listan, CSV och PDF.
- "Redan avrundade värden kan inte återskapas" stämmer inte före uppgraderingen: decimalen finns kvar
  i FLOAT-värdet och bara visningen är avrundad. `ROUND(dubbelvärdet, 1)` ger tillbaka en inmatning med
  en decimal upp till 1 048 576 km (flyttalssteget är högst 0,0625). Vägen via text kastar den för gott.

## Uppgradering av befintlig databas

| # | Risk | S | K | Hantering (bevis) |
|---|---|---|---|---|
| U1 | Typbytet förvanskar sparade värden (se tabellen). "Alla resor finns kvar" blir ändå grönt. | H | H | Test: läs varje värde genom API:t före och efter, exakt likhet. Värden: 0, NULL, 12.2, 12.5, 45678.9, 99999.9, 123456.7, i alla fem km-kolumnerna. |
| U2 | Decimaler från 100 000 km som går att rädda kastas vid uppgraderingen. | H | M | Beslut PO (fråga 1). Test enligt beslutet. |
| U3 | Testet utgår bara från schemat före 001. Driften är skapad av `create_all` med alla kolumner och utan `alembic_version`, där `upgrade head` faller på 001. | H | H | Test mot båda utgångslägena: före 001, och dagens FLOAT-schema utan versionsmärkning (ny fryst sql-fil). |
| U4 | Uppgraderingen avbryts halvvägs (varje ALTER committas för sig) eller körs två gånger. | M | H | Test: kör två gånger; kör på databas där en tabell redan är DOUBLE. Samma värden. En variant som går via ny kolumn och DROP får inte kunna tappa data vid omkörning. |
| U5 | `MODIFY` tappar `NOT NULL` (`odometer_snapshots.value_km`) eller annat. | M | M | Schemajämförelsen i `test_migrationer.py` (uppgraderad mot nyskapad) täcker typ, null, index, nycklar. |
| U6 | Ny image startas utan att uppgraderingen körts. Inget går sönder synligt (till skillnad från en saknad kolumn), decimaler fortsätter försvinna, och utan `float_slack` nekas avslut med 123456,9 mot start som läses 123457. | H | M | Design (fråga 2) och test mot FLOAT-databas med nya API:t. |
| U7 | Dokumenterade steg går inte att köra där de behövs: imagen har varken alembic eller `scripts/`, och den som kör `docker-compose.prod.yml` har inget utcheckat repo. | M | H | Prov en gång: README:s kommandon ordagrant mot byggd image, egen MariaDB, gamla data. |
| U8 | Fel databas uppgraderas (bara `prod.yml` ger SQLite), eller steget faller på PostgreSQL/SQLite. | M | M | Steget skriver ut dialekt och databas (aldrig lösenord) och vad som ändrats. PostgreSQL och SQLite har redan 8 byte enligt sina typregler (inte provat här): steget ska lyckas utan ändring. Prov på SQLite och PostgreSQL. |
| U9 | Ingen säkerhetskopia, eller en som inte går att läsa tillbaka. | M | H | README: dumpa först. Prov i U7 läser tillbaka dumpen. Inte mätt: en vanlig dump kan skriva FLOAT med sex siffror och då tappa det U2 räddar. |
| U10 | Skrivningar under uppgraderingen. | L | M | README: stoppa API:t först, eller en engångscontainer medan det står. Accepteras därefter. |

Driftens databas och containrar används aldrig i prov. Att köra uppgraderingen i drift är människans steg.

## Beteendet efter ändringen

| # | Risk | S | K | Hantering |
|---|---|---|---|---|
| B1 | Utan `float_slack`: resor vars start redan är sparad avrundad uppåt (även en pågående) nekar det verkliga slutvärdet. | M | M | U2 löser det för det som går att rädda. Test: pågående resa från före uppgraderingen går att avsluta. |
| B2 | Slut strax under start godtas. | L | M | Test: start 123456,7, slut 123456,6 ger 400 (finish, create, update). |
| B3 | Sparade `distance_km` är redan räknade från avrundad start (11,9 i stället för 12,2). | H | L | Räknas inte om (kan vara ifylld för hand). Accepteras och sägs i README/CHANGELOG. |
| B4 | `default_distance_km` eller `odometer_snapshots` glöms. | M | L | Schemajämförelsen (U5). |
| B5 | `make migrate` finns kvar och är trasigt, eller README:s "DB/migration" blir inaktuell. | M | M | Granska; `test_readme.py` körs i sviten. |

Strikta xfail `test_matarstallning_med_decimal_over_100000_lases_tillbaka` tas bort som markering.
Kriterium 1 prövas via start och finish (inte `POST /trips`) och läses tillbaka med `GET`.

## Om #20 tas med

- Gränser som läggs på svarsmodeller gör gamla rader (negativ mätarställning) oläsliga: 500 i listan. Bara indata valideras; test med sådan rad.
- Med DOUBLE går 1e308 att spara, och summor blir `inf` (500 i export/JSON). Kriteriet behöver en övre gräns, inte bara `nan`/`inf`.
- 422 har `detail` som lista; kontrollera att webben visar ett begripligt besked, inte `[object Object]`.
- En redan sparad HA-token med å ska ge 4xx/502 vid avläsning, inte bara nekas när den sparas.

## Om #21 tas med

- Längdgräns räcker inte: redan sparad lång text måste gå att exportera. Test med rad inlagd förbi gränsen.
- Nytt typsnitt måste följa med i imagen (`python:3.12-slim` har inga) och få spridas. Bevis mot byggd image.
- Emoji finns knappast i något vanligt typsnitt: kriteriet bör bara lova latinska tecken ("Łódź").
- Lång text finns även i förare och regnr, och flera radbrytningar i syfte; pröva att summor och sidor stämmer.
- `tests/pdftext.py` kan behöva klara det nya typsnittet, annars blir testet fel och inte koden.

## Arkitektens sömmar

`design.md` finns inte ännu. Sömmarna från #14 (HTTP mot riktig process, `alembic upgrade head` följt av
schema) räcker inte: den andra prövar inte uppgraderingsvägen som driften ska använda. Det behövs en söm
för det dokumenterade uppgraderingskommandot (kör det som process mot en databas med gamla data, läs sedan
genom API:t).
