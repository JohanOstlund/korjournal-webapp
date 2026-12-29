# Riskanalys issue #17

Paketet är avgjort: bara #17. Uppdaterad efter `design.md` och ADR 0001.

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

### Migration 003:s avrundning (7 siffror), mätt på MariaDB 11 med spikens tre SQL-steg

| Inmatat | Antal | Skiljer mot det som visats | Skiljer mot inmatat |
|---|---|---|---|
| en decimal under 100 000 | 999 999 | 0 | 0 |
| tre decimaler under 100 | 99 999 | 0 | 0 |
| två decimaler 10 000-100 000 | 300 000 | 270 000 | 0 |
| tre decimaler 1 000-10 000 | 300 000 | 270 000 | 0 |
| en decimal 100 000-1 000 000 | 400 000 (stickprov) | 360 000 | 0 |
| åtta siffror 10 000-100 000 | 300 000 | 268 808 | 270 000 |
| två decimaler 100 000-300 000 | 200 000 | 178 657 | 180 000 |
| en decimal över 1 000 000 | 50 000 | 45 000 | 45 000 |

I ingen mängd skiljer det nya värdet mer än en halv sjätte siffra från det visade.

Regeln "under 100 000 exakt som före" håller alltså inte ordagrant: ett värde med sju siffror
(12345,67, visat 12345,7) blir 12345,67. Det är det inmatade värdet, så 003 godtas. Regeln som gäller,
och som testas:

1. Högst sex signifikanta siffror: läses exakt som före.
2. Sju siffror, och en decimal upp till 1 000 000 km: läses exakt som inmatat.
3. Alltid: högst en halv sjätte siffra från det som visades före.

## Uppgradering av befintlig databas

| # | Risk | S | K | Hantering (bevis) |
|---|---|---|---|---|
| U1 | Typbytet förvanskar sparade värden. | H | H | Design: D2. Test: regeln ovan med 0, NULL, 12,2, 99999,9, 12345,67, 123456,7, 200000,3 i alla fem kolumnerna. |
| U2 | Dolda decimaler kastas. | L | M | Design: D2. Samma test. |
| U3 | Dagens omärkta schema (driftens läge) provas inte. | H | H | Ny fryst SQL-fil med dagens schema och FLOAT-värden, vid sidan av den före 001. |
| U4 | Avbruten eller upprepad körning. | M | H | Test: (a) kolumner i DECIMAL före UPDATE, med en redan avrundad rad, (b) en tabell DOUBLE och resten FLOAT, (c) två körningar. |
| U5 | `MODIFY` tappar `NOT NULL` eller annat. | M | M | Schemajämförelsen uppgraderad mot nyskapad, från båda utgångslägena. |
| U6 | Ny image före uppgradering: avrundning som förut, och avslut kan nekas. | M | M | Accepteras med dokumenterad ordning (README, CHANGELOG, `/deploy`). Loggvarning avgör PO. |
| U7 | De dokumenterade stegen går inte mot imagen. | M | H | Engångsprov mot byggd image på slutlig commit, med README:s `compose run`-rader ordagrant (spiken använder `docker run`). |
| U8 | Fel `-f`-filer ger SQLite. Eftersom 001 och 002 nu hoppar över saknade tabeller kan kommandot lyckas mot en tom fel databas. | M | M | README säger vilken rad i utskriften som visar MariaDB/MySQL (eller 003 skriver ut vad den ändrat). Kontrollera i U7. |
| U9 | Säkerhetskopian tappar de dolda decimalerna (arkitekten har mätt). | H | L | Accepteras, står i README: den återger journalen som den visas före. |
| U10 | Skrivningar under uppgraderingen. | L | M | `stop api` i de dokumenterade stegen. |
| U11 | `downgrade` till FLOAT avrundar värden som inmatats efter uppgraderingen. Gamla imagen behöver det inte. | L | H | Förslag: `downgrade` i 003 gör ingenting (som spiken). |
| U12 | NAS:ens MariaDB-version kan bete sig annorlunda än 11. | L | H | Inte provat. README: säkerhetskopia först, kontrollera några resor efteråt. |

Driftens databas och containrar används aldrig i prov. Att köra uppgraderingen i drift är människans steg.

## Beteendet efter ändringen

| # | Risk | S | K | Hantering |
|---|---|---|---|---|
| B1 | Utan `float_slack`: resor vars start redan är sparad avrundad uppåt (även en pågående) nekar det verkliga slutvärdet. | M | M | D2 löser det för det som går att rädda. Test: pågående resa från före uppgraderingen går att avsluta. |
| B2 | Slut strax under start godtas. | L | M | Test: start 123456,7, slut 123456,6 ger 400 (finish, create, update). |
| B3 | Sparade `distance_km` är redan räknade från avrundad start (11,9 i stället för 12,2). | H | L | Räknas inte om (kan vara ifylld för hand). Accepteras och sägs i README/CHANGELOG. |
| B4 | `default_distance_km` eller `odometer_snapshots` glöms. | M | L | Schemajämförelsen (U5). |
| B5 | `make migrate` finns kvar och är trasigt, eller README:s "DB/migration" blir inaktuell. | M | M | Granska; `test_readme.py` körs i sviten. |

Strikta xfail `test_matarstallning_med_decimal_over_100000_lases_tillbaka` tas bort som markering.
Kriterium 1 prövas via start och finish (inte `POST /trips`) och läses tillbaka med `GET`.

## Sömmar

Godkända: (1) `alembic upgrade head` som process, sedan API:t och schemat; (2) HTTP mot riktig API-process.
Ingen ny söm. Tillägg inom söm 1: `odometer_snapshots.value_km` läses direkt ur databasen (API:t visar den
inte), och avbrutna lägen byggs med SQL före körningen. Imagen och compose-raden bevisas bara med U7.
