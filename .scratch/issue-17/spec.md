# Mätarställningar sparas exakt, även från 100 000 km (issue #17)

Status: ready-for-agent

## Problem Statement
Min bil har gått över 10 000 mil. Journalen avrundar då mätarställningen till sex siffror: jag skriver 123456,7 och läser 123457. Sträckan i en resa som avslutas räknas från det avrundade värdet, så underlaget till reseavdraget kan visa upp till en kilometer fel per resa.

## Solution
Det jag matar in läses tillbaka oförändrat. Jag som driftar en befintlig databas uppgraderar den med ett dokumenterat kommando, får tillbaka de decimaler som i dag är dolda, och ingenting annat i journalen ändras.

## User Stories
1. Som förare vill jag att en mätarställning med decimal läses tillbaka som jag skrev den, så att sträckan blir rätt.
2. Som förare vill jag kunna avsluta och ändra en resa mot det verkliga startvärdet, så att rimlighetskontrollen inte behöver en marginal.
3. Som förare vill jag få tillbaka redan sparade decimaler, så att gamla resor i export och PDF stämmer.
4. Som förare vill jag att värden som redan visas rätt ser likadana ut efter uppgraderingen, så att ett redan redovisat underlag inte ändras.
5. Som driftansvarig vill jag uppgradera med ett kommando ur API-imagen, utan utcheckat repo och utan att veta vilken version databasen har.
6. Som driftansvarig vill jag kunna köra kommandot igen efter ett avbrott utan att tappa något.
7. Som driftansvarig vill jag få veta om jag startat nya API:t mot en databas som inte uppgraderats.

## Implementation Decisions
- De fem km-kolumnerna (resans start, slut och sträcka, mätaravläsningens värde, mallens standardsträcka) blir dubbel precision. Latitud och longitud rörs inte.
- Migrationerna följer med i API-imagen. `alembic upgrade head` i en engångscontainer (`run --rm --no-deps api`, med driftens egna compose-filer) är enda uppgraderingsvägen. Varje migration hoppar över det som redan finns (ADR 0001).
- `make migrate` och det fristående skriptet för HA-kolumnen tas bort.
- Bara MariaDB/MySQL ändras. På PostgreSQL och SQLite lyckas kommandot utan att ändra värden.
- **Återställningsregeln:** ett sparat km-värde under 100 000 läses efter uppgraderingen exakt som före. Från 100 000 avrundas det sparade värdet till en decimal. NULL och 0 förblir NULL och 0. Regeln gäller värdet, inte kolumnen.
- Uppgraderingen går att köra om efter avbrott utan att ett värde blir oavrundat eller avrundas två gånger. Kolumner som redan är dubbel precision rörs inte. Inmatade värden avrundas aldrig. Home Assistants mätarvärde avrundas till en decimal när det hämtas: en sensor kan ge många decimaler (76543,2109375), som FLOAT hittills har dolt och som annars syns i lista, CSV och PDF.
- Varje migration, även 003, hoppar över tabeller som saknas och loggar under `alembic.` så att raderna syns i utskriften.
- Säkerhetskopiornas filnamn har datum och klockslag.
- SQLite med bara grundfilens compose har ingen namngiven volym och uppgraderas enligt ett eget undantag i README (ADR 0001).
- Kommandot säger vilken databastyp och databas det arbetar mot (aldrig lösenord) och vilka kolumner det ändrar.
- Avrundningsmarginalen i avsluta-resa tas bort: ett slut under start nekas med 400, lika vid avsluta, skapa och ändra.
- Startar API:t mot MariaDB/MySQL där någon av kolumnerna fortfarande är FLOAT loggas en varning som nämner uppgraderingskommandot. API:t startar ändå och ändrar ingenting. Kan kontrollen inte göras hindrar det inte starten.
- Sparade sträckor räknas inte om.
- Dokumenterad ordning: hämta image, säkerhetskopia, stoppa API:t, uppgradera, starta. README säger att en vanlig dump skriver FLOAT med sex siffror, så att en återläst dump saknar de dolda decimalerna, och att den gamla imagen fungerar mot en uppgraderad databas.

## Testing Decisions
Tester går genom det användaren och driften märker.
- **Uppgraderingssömmen:** uppgraderingskommandot som process mot riktig MariaDB med gamla data, sedan läsning genom API:t och jämförelse av schemat mot en nyskapad databas. Två utgångslägen: schemat före 001, och dagens omärkta schema (fryst SQL-fil). Förebild: de befintliga migrationstesterna.
- **HTTP-sömmen:** riktig API-process mot MariaDB. Förebild: resetesterna. Det strikta xfail-testet blir ett vanligt test.
- **Byggd image (en gång):** README:s kommandon ordagrant mot byggd image och egen MariaDB med gamla data, inklusive återläsning av dumpen, samt PostgreSQL och SQLite.
- Värden från 100 000 testas för sig: data som visas likadant före och efter säger inget om återställningen.
- Driftens databas och containrar används aldrig.

## Acceptanskriterier
1. Start 123456,7 och slut 123468,9 via starta och avsluta läses båda tillbaka oförändrade och sträckan är 12,2.
2. Given start 123456,7, när slut 123456,6 anges vid avsluta, skapa eller ändra: 400. Slut 123456,7 godtas.
3. Given en databas före 001 eller dagens omärkta, när uppgraderingen körts en och två gånger: alla rader finns kvar, kolumnerna är `DOUBLE`, `value_km` är fortfarande `NOT NULL`, och schemat stämmer med en nyskapad databas.
4. Värden genom uppgraderingen, i alla fem kolumnerna:

| Inmatat | Läses före | Läses efter |
|---|---|---|
| NULL | NULL | NULL |
| 0 | 0 | 0 |
| 1024,125 | 1024,12 | 1024,12 |
| 12,2 | 12,2 | 12,2 |
| 12,5 | 12,5 | 12,5 |
| 45678,9 | 45678,9 | 45678,9 |
| 99999,9 | 99999,9 | 99999,9 |
| 12345,67 | 12345,7 | 12345,7 |
| 123456,7 | 123457 | 123456,7 |
| 123457 | 123457 | 123457 |
| 700000,1 | 700000 | 700000,1 |

5. En avbruten uppgradering (en tabell halvvägs, en annan klar) körs om och ger samma värden som en oavbruten.
6. En pågående resa från före uppgraderingen med start 123456,7 går att avsluta med 123456,9.
7. PostgreSQL och SQLite: kommandot lyckas två gånger och värdena är oförändrade. En tom databas går också.
8. Nya API:t mot en FLOAT-databas startar, loggar varningen med kommandot och ändrar inget schema. Mot en uppgraderad eller nyskapad databas loggas ingen varning.
9. README:s kommandon fungerar ordagrant mot byggd image. `make migrate` finns inte.

## Out of Scope
- #20 (orimliga indata) och #21 (PDF).
- Omräkning av sparade sträckor.
- Automatisk uppgradering vid start.
- Att köra uppgraderingen i drift: människans steg.

## Antaganden att verifiera
1. Ingen mätare ger mer än en decimal. Från 100 000 km återställs därför en decimal.
2. Under 100 000 km ska journalen se ut exakt som förut, även om en inmatad andra decimal då går förlorad för gott (12345,67 förblir 12345,7).
3. Sparade sträckor som räknats från ett avrundat värde (11,9 i stället för 12,2) lämnas, eftersom en sträcka kan vara ifylld för hand. Raden kan därför visa mätarställningar vars skillnad inte är sträckan.
4. Ett kort stopp av API:t under uppgraderingen går bra.
5. En varning i loggen räcker som skydd mot glömd uppgradering; API:t ska inte vägra starta.
6. Inget värde över 1 000 000 km förekommer (ovanför det räcker inte FLOAT för att återskapa en decimal).

## Further Notes
Issuet säger att avrundade värden inte kan återskapas och föreslår ett rakt typbyte. Mätningar visar att decimalen finns kvar i FLOAT-värdet och att ett rakt typbyte förvanskar 12,2 till 12,199999809265137.
