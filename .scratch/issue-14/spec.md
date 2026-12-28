# Spec: testsvit för API:t (issue #14)

Status: ready-for-agent

## Problem Statement

Ägaren av körjournalen kan inte merga en ändring i API:t utan att själv prova för hand. CI visar att API:t startar, att det går att logga in och att webben bygger, men inte att något räknas eller sparas rätt. Fel i en körjournal märks ofta först vid deklarationen.

## Solution

En testsvit som körs i CI mot MariaDB och går röd när resor, behörighet, export, Home Assistant-kopplingen eller migrationer går sönder. Den prövar bara det publika gränssnittet, så att den överlever uppdelningen i #11. De fel den hittar rättas här när rättningen är liten, annars blir de synliga, strikta xfail och förslag till backloggen.

## User Stories

1. Som ägare vill jag att CI prövar att resor startas, avslutas, skapas, ändras och tas bort rätt, så att jag kan merga utan att klicka igenom det.
2. Som förare vill jag att ogiltiga tider och mätarställningar avvisas med ett begripligt besked, så att journalen inte får orimliga uppgifter.
3. Som användare vill jag veta att ingen annan kommer åt mina resor, mallar och inställningar.
4. Som användare vill jag kunna skapa en API-token som fungerar och som slutar fungera när jag tar bort den.
5. Som deklarant vill jag att årets export har rätt resor och summor, även med å, ä och ö.
6. Som förare vill jag att ett trasigt eller tyst Home Assistant ger ett tydligt fel och aldrig ett påhittat värde.
7. Som driftansvarig vill jag veta att en databas från före migrationerna kan uppgraderas och stämmer med modellerna.
8. Som utvecklare vill jag köra sviten lokalt med ett kommando, utan att kunna träffa driftens databas eller ett riktigt Home Assistant.

## Acceptanskriterier

Exempelvärden: regnr `ABC123`, datum i 2025. Mätarvärden i testdata har högst sex siffror där inget annat sägs.

### Resor
- Given en pågående resa med start 1000 och syfte "Kundbesök Åre", when listan hämtas på nytt och resan avslutas med slut 1012,5 utan syfte, then är syftet "Kundbesök Åre" och sträckan 12,5.
- Given en pågående resa för `ABC123`, when en till startas för samma regnr, then 400.
- Given en färdig resa 08:00-09:00, when en resa 08:30-09:30 skapas för samma regnr, then 400.
- Given start 10:00, when create, update eller finish får sluttid 10:00 eller 09:00, then 400 och inget ändras.
- Given start 1000, when create, update eller finish får slut 999, then 400 med ett besked på svenska som nämner båda värdena, och en pågående resa är fortfarande pågående. When finish sedan får slut 1001, then lyckas den.
- Given start 1000, when slut är 1000, then godtas resan med sträckan 0.
- Given en pågående resa med start 123456,7, when den avslutas med slut 123456,7 eller 123456,9, then 200 och sträckan är inte negativ.
- Given `distance_km` -5, then 400.
- Given en resa 1000-1012, when den ändras så att ett eller båda mätarvärdena saknas och utan `distance_km`, then är sträckan tom.
- Given `started_at` `2025-03-01T10:00:00+02:00`, then sparas och returneras 08:00 (UTC). Blandad tid med och utan tidszon i samma anrop ger aldrig 500.
- Ändra och ta bort: ändringen syns i listan; en borttagen resa finns inte kvar och kan inte avslutas.

### Behörighet och API-token
- Given A har en pågående resa, when B avslutar med A:s regnr, then 404 och A:s resa pågår fortfarande.
- Given användarna A och B, when B ändrar, tar bort eller avslutar A:s resa, mall eller token, then 404 och A:s data är oförändrad. B:s listor och export innehåller inget av A:s, och A:s inställningar syns inte för B.
- Utan inloggning ger skyddade vägar 401. Adminvägarna ger 403 för en vanlig användare.
- Given en inloggad användare, when en API-token skapas, then 200 och klartexten lämnas en gång; `GET /trips` med den ger 200; efter borttagning 401.
- Given en användare utan data, when admin tar bort den, then lyckas det. Given en användare med resor, mallar, token eller inställningar, then 409 med förklaring och allt finns kvar.
- Sex inloggningsförsök på en minut från samma klient: det sjätte ger 429.

### Export
- Given för 2025 resor med 10, 12,5 och 0 km, syfte "Överlämning i Växjö", och en resa 2024-12-31, when CSV och PDF hämtas för 2025, then finns precis 2025 års tre färdiga resor, summan av kolumnen "Antal km" är 22,5, PDF:ens totalsumma är 22,5 km, månadssummorna stämmer och å, ä, ö går att läsa.
- En pågående resa och en annan användares resor finns inte med. Filter på regnr ger bara det fordonet.
- En resa med 0 km har `0` i CSV och i PDF, inte tomt fält. Samma sak för mätarställningen 0.
- CSV och PDF behåller decimalpunkt (`22.5 km`).

### Home Assistant (mot ett låtsas-HA)
- Given HA svarar `1234.5`, when poll eller force-och-poll anropas, then 200 och `value_km` 1234.5.
- Given HA svarar inte inom tidsgränsen, then 504 i klartext.
- Given HA går inte att nå, svarar med fel (t.ex. 401, 404, 500) eller med något som inte är ett ändligt tal (`unavailable`, `nan`, 200 utan JSON), then 502 i klartext med HA:s statuskod när en finns. HA:s 401 blir aldrig API:ts 401. Inget värde returneras.
- Given kopplingen är låst till `ABC123`, when poll gäller `XYZ999`, then 409 och HA anropas inte.

### Migrationer
- Given en databas med schemat från före migrationerna, med en användare, en resa och en HA-inställning, when `alembic upgrade head` körs och API:t startas, then går det att logga in, resan (med å, ä, ö) och inställningen finns kvar, och kolumner (namn, typ, null), index och främmande nycklar stämmer med en databas som API:t skapat från tomt.

### Körning
- CI kör sviten mot MariaDB; hela API-jobbet tar högst några minuter.
- README beskriver ett kommando för lokal körning.
- Utan angiven testdatabas avbryter sviten med ett tydligt fel; den hoppar inte över testerna.
- För varje av de fem punkterna visas att ett test går rött när en regel tillfälligt bryts.

## Implementation Decisions

- Produktkoden ändras bara för det kriterierna kräver: skapande av API-token, alembics miljöfil, validering och tidszoner för resor, svar på radering och HA-fel, värdet 0 i CSV.
- Ogiltiga värden ger 400 även i finish. Webben har ett fält för slutmätarställning och kan redigera en pågående resa, så en resa går alltid att avsluta.
- Tider med tidszon räknas om till UTC före lagring. Redan sparade resor ändras inte. Webben skickar redan UTC.
- Ingen summarad läggs till i CSV.
- Ingen databaskolumn ändras.

## Testing Decisions

- Tre sömmar: HTTP mot en riktig API-process, ett låtsas-HA som riktig HTTP-server valt via inställningarna, och `alembic upgrade head` följt av schemat i databasen. Inga importer av appen, inga mockar.
- MariaDB, aldrig SQLite. Egen slumpad databas per körning; ny användare och nytt regnr per test.
- Ett test skriver aldrig fast fel beteende som väntat. Kända, orättade fel blir strikta xfail (som bara godtar ett misslyckat påstående, `AssertionError`) med länk till förslaget.
- Prior art: CI:s röktest (start och inloggning), som behålls.

## Strikta xfail (orättat i denna sprint)

- Mätarställningar med decimaler från 100 000 km avrundas vid lagring: 123456,7 ska läsas tillbaka som 123456,7. Kräver kolumnändring i drift.
- Export ska följa svensk tid: en resa 1 januari 00:30 svensk tid hör till det nya året och får det datumet.

## Out of Scope

Webbläsartester, uppdelningen av `main.py` (#11), oanvänd gammal kod, kolumnändringar, att köra migrationer i drift, övriga fel i README och `make migrate`.

## Antaganden att verifiera

1. Små rättningar i produktkoden välkomnas, inklusive att API:t nu avvisar ogiltiga värden. En äldre resa med slut före start måste rättas innan den kan sparas om.
2. Ingen egen automation förlitar sig på att finish godtar ett lägre slutvärde eller att HA:s statuskod skickas vidare.
3. Driftens databas är skapad av API:t vid start plus handkörda ändringar. "Före migrationerna" är schemat från före 2025-10-12.
4. En användare med data ska inte kunna raderas tillsammans med datan.
5. Den avrundade mätarställningen kan vänta till ett eget beslut, eftersom det kräver `ALTER` mot driften.

## Further Notes

Varje ticket skriver sin egen CHANGELOG-rad under `Unreleased` / `Fixed`. Den som mergar sist av denna och PR #16 slår ihop rubrikerna.
