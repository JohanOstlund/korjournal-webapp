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

### Facit för migration 003 (ticket 02)

Specens kriterium 4: under 100 000 läses värdet exakt som före (databasens egen text för FLOAT),
från 100 000 avrundas det till en decimal. 12345,67 läses 12345,7 före och efter, och testet ska
kräva det. Min tidigare mätning av 7 siffror gällde en äldre variant och är struken.

## Uppgradering av befintlig databas

| # | Risk | S | K | Hantering (bevis) |
|---|---|---|---|---|
| U1 | Typbytet förvanskar sparade värden. | H | H | Design D2. Test ticket 02: värdetabellen i specens kriterium 4 (med 1024,125 och 12345,67), alla fem kolumnerna. |
| U2 | Dolda decimaler från 100 000 km kastas. | L | M | Design D2. Samma test. |
| U3 | Dagens omärkta schema (driftens läge) provas inte. | H | H | **Täckt** (ticket 01): `test_migrationer.py`, utgångslägena `fore_001`, `omarkt`, `omarkt_utan_vehicle_reg`. |
| U4 | Avbruten eller upprepad körning. | M | H | Test: (a) kolumner i DECIMAL före UPDATE, med en redan avrundad rad, (b) en tabell DOUBLE och resten FLOAT, (c) två körningar. |
| U5 | `MODIFY` tappar `NOT NULL` eller annat. | M | M | Schemajämförelsen uppgraderad mot nyskapad, från båda utgångslägena. |
| U6 | Ny image före uppgradering: avrundning som förut, och avslut kan nekas. | M | M | Accepteras med dokumenterad ordning (README, CHANGELOG, `/deploy`). Loggvarning avgör PO. |
| U7 | De dokumenterade stegen går inte mot imagen. | M | H | Engångsprov mot byggd image på slutlig commit, med README:s `compose run`-rader ordagrant (spiken använder `docker run`). |
| U8 | Fel `-f`-filer ger SQLite och en körning som ser lyckad ut. | M | M | **Täckt** (ticket 01): raden `Databas:`, test och README. |
| U9 | Säkerhetskopian tappar de dolda decimalerna (arkitekten har mätt). | H | L | Accepteras, står i README: den återger journalen som den visas före. |
| U10 | Skrivningar under uppgraderingen. | L | M | `stop api` i de dokumenterade stegen. |
| U11 | `downgrade` till FLOAT avrundar värden som inmatats efter uppgraderingen. Gamla imagen behöver det inte. | L | H | Förslag: `downgrade` i 003 gör ingenting (som spiken). |
| U12 | NAS:ens MariaDB-version kan bete sig annorlunda än 11. | L | H | Inte provat. README: säkerhetskopia först, kontrollera några resor efteråt. |
| U13 | Dumpen läses tillbaka ovanpå den uppgraderade databasen. `alembic_version` blir kvar, nästa uppgradering hoppar över allt och säger ingenting. Återskapat i ticket 01: före 001, `is_admin` saknas efter andra körningen. | L | H | README säger "tom databas" men inte varför. Förslag: säg det, eller `DROP TABLE alembic_version` i återläsningssteget. |
| U14 | `deploy.md`:s dumprad läser `.env` med `grep`/`awk`: citerat värde ger tom dump (exit 2), fast compose godtar det. | L | L | Ta bort citattecken i `E()`. Felet syns, ingen data rörs. |

**Efter ticket 02 (a7c823a).** U1, U2, U4, U5, B1, B2 och B4 är täckta av sviten. Dessutom provat en gång:
gamla API:t skrev 615 värden per kolumn, uppgraderingen dödades mitt i och kördes om, nya API:t läste.
Inga avvikelser, och gamla API:t läste samma CSV mot den uppgraderade databasen. U6 är täckt av
varningen och dess tester.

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
