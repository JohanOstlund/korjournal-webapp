# Orimliga värden ger ett begripligt fel i stället för 500 (issue #20)

## Problem Statement

Den som skriptar mot API:t, eller klistrar in fel sak i ett fält, får `500` utan förklaring för värden som inte går att räkna med eller inte ryms. Vissa orimliga värden sparas i stället utan invändning, och Home Assistant kan ge en negativ mätarställning som godtas.

## Solution

API:t avvisar värdet med `400` eller `422`, säger vad som är fel och sparar ingenting. Ett orimligt värde från Home Assistant ger `502` och inget värde. Det som redan är sparat går att visa, exportera, avsluta och rätta.

## User Stories

1. Som skriptare vill jag få `422` med fältets namn när jag skickar `nan`, `inf` eller en orimlig mätarställning, så att jag kan rätta mitt skript.
2. Som skriptare vill jag få `422` för ett år, en tidpunkt, en giltighetstid eller en väntetid utanför det möjliga, så att jag inte felsöker servern.
3. Som förare vill jag få veta när en text är för lång, så att jag kan korta den.
4. Som förare vill jag få veta direkt att jag klistrat in fel sak som HA-token, så att jag inte upptäcker det vid nästa resa.
5. Som förare vill jag aldrig få en negativ eller orimlig mätarställning från Home Assistant ifylld, så att journalen stämmer.
6. Som admin vill jag få veta att ett lösenord är för långt, så att jag kan välja ett annat.
7. Som användare med ett långt lösenord sedan tidigare vill jag kunna logga in även efter en ombyggd API-image.
8. Som förare med ett udda värde redan sparat vill jag kunna avsluta, visa, exportera och rätta resan.

## Implementation Decisions

- Regeln är "aldrig 500" för all indata av samma slag som issuets exempel, i båda ändar av värdemängden.
- Strängar med NUL-tecken avvisas med `422` i alla indatamodeller (PostgreSQL kan inte spara dem).
- Att ge en mall samma namn som en annan ger `400` även när namnet är tomt.
- `422` för regler i indatamodellerna och frågeparametrarna, `400` för regler i koden. Befintliga `400` i resevalideringen ligger kvar (även negativ sträcka).
- Valideringsfel behåller formen `{"detail": [{"type", "loc", "msg"}]}`, men ekar inte det avvisade värdet. Utan det blir felsvaret för `nan` självt en `500`, och inklistrade hemligheter ekas inte.
- Mätarställning 0 till 10 000 000 km, även i start, avslut och ny eller ändrad resa. Sträcka, även mallens förvalda, högst 10 000 000 och inte negativ. Endast ändliga tal.
- Ingen årsgräns på resors tidpunkter. Bara en tidpunkt som inte går att räkna om till UTC avvisas.
- `year` i CSV och PDF: 1 till 9998, även `year=0`.
- `expires_days`: 1 till 36500. `wait_seconds`: 0 till 120.
- Text i fält med fast kolumnbredd får högst kolumnens längd. All annan fritext högst 10 000 tecken. Strängar med ogiltiga Unicode-tecken (ensamt surrogat) avvisas, i alla indata, även inloggningen. I `force_data_json` gäller det både nycklar och värden (`400`).
- Nytt lösenord (skapa användare, byta lösenord): minst 8 tecken som förut, högst 72 byte i UTF-8, annars `400`. Ett lösenord över 72 byte som sparats med en äldre `bcrypt` (som bara läste de första 72 byten) går fortfarande att logga in med.
- HA-token: bara utskrivbar ASCII. Kontrolleras både när den sparas (`400`, inget i anropet sparas) och när den används (`400`, Home Assistant anropas inte), så att redan sparad token och `HA_TOKEN` täcks. Felet ekar aldrig token.
- Råvärdet från Home Assistant under 0 eller över 10 000 000 ger `502` (även `-0.04`). `0` och `-0.0` godtas som 0. Forcerad avläsning beter sig likadant.
- Reglerna gäller det som skickas in, inte sparade värden. Läsning och export får inga gränser.
- Ingen databasändring, inget nytt beroende, ingen ändring i webben.

## Testing Decisions

- Bara yttre beteende: HTTP mot riktig API-process och MariaDB (SQLite kontrollerar inte längder), med låtsas-HA där Home Assistant ingår. Inga nya sömmar.
- Varje avvisning testas i par med närmaste godtagna värde.
- `nan` och `inf` skickas som rå JSON.
- Sparade udda värden läggs in direkt i testdatabasen.
- Efter ett avvisat anrop läses det tillbaka att inget ändrats.
- Förebilder: repots befintliga tester av resor, export, behörighet och Home Assistant.

## Acceptanskriterier

Resor och mallar
1. Given en inloggad förare, when `POST /trips`, `/trips/start`, `/trips/finish`, `PUT /trips/{id}` eller en mall får `NaN`, `Infinity`, `"nan"`, `"inf"` eller `1e309` som mätarställning eller sträcka, then `422` som pekar ut fältet, och inget sparas.
2. Given samma anrop, when mätarställningen är `-5`, `10000000.1` eller `1e308`, then `422`. When den är `0`, `123456.7` eller `10000000`, then godtas den.
3. Given en mall, when förvald sträcka är `-5`, then `422`. Given en resa, when sträckan är `-5`, then `400` som förut.
4. Given en ny resa, when starttiden är `0001-01-01T00:00:00+02:00` eller `9999-12-31T23:00:00-02:00`, then `422`. When den är `0001-01-01T00:00:00` utan zon, then godtas den som förut.
5. Given en resas `vehicle_reg` på 33 tecken eller förare på 191, then `422`; 32 respektive 190 godtas. Given mallens regnr på 65 tecken, then `422`; 64 godtas. Given syfte på 10 001 tecken, then `422`; 10 000 med `å` godtas. Samma gäller mallens namn, förare och texter.
6. Given `"purpose": "\ud800"` eller `"vehicle_reg": NaN`, then `422`, aldrig `500`.
7. Given en sparad resa med startmätarställning `-5` utan sluttid, when den avslutas med slutvärde `100`, then `200`. Listan och CSV och PDF för året svarar `200`. When `PUT` skickar tillbaka `-5`, then `422`; med rättat värde `200`.

Export, API-token och konton
8. Given `year` = `-1`, `0`, `9999`, `10000` eller ett tal med 20 siffror, when CSV eller PDF hämtas, then `422`. `year=1` och `year=9998` svarar som förut.
9. Given `expires_days` `36501` eller `3000000`, then `422`; `36500` godtas.
10. Given tokennamn på 101 tecken eller `scope` på 101, then `422`; 100 godtas (även 100 emoji).
11. Given ett användarnamn längre än kolumnen, then `422`.
12. Given ett lösenord på 73 byte (även `å` gånger 37, 74 byte), when användare skapas eller lösenord byts, then `400` eller `422` på begripligt sätt, och inget ändras. 72 byte godtas och går att logga in med.
13. Given ett konto vars sparade hash gjorts av de första 72 byten i ett 80 tecken långt lösenord, when användaren loggar in med hela lösenordet, then `200`. Fel lösenord ger `401` som förut.

Home Assistant
14. Given en HA-token `abcå` eller med typografisk apostrof, radbrytning mitt i, when den sparas, then `400`, och den tidigare token ligger kvar. Med NUL: `422`, och den tidigare token ligger kvar.
15. Given en sådan token redan sparad eller i `HA_TOKEN`, when poll eller force anropas, then `400`, och Home Assistant har inte anropats.
16. Given att Home Assistant svarar `-1`, `-0.04`, `10000001` eller `1e308`, when poll eller force anropas, then `502` och inget värde. Svaren `0`, `-0.0` och `10000000` ger `200`.
17. Given `wait_seconds` `-1`, `121` eller ett enormt tal, then `422`, och Home Assistant har inte anropats. `0` godtas.
18. Given för lång entitet, `ha_vehicle_reg`, force-domän eller force-tjänst, eller HA-URL eller token över 10 000 tecken, when inställningarna sparas, then `422` och inget sparas. Given för stor `force_data_json`, then `400` eller `422`. Given `ha_vehicle_reg` på 64 `ß` (128 tecken som versaler), then `400` eller `422` och inget sparas. Given `force_data_json` så djupt nästlad att den inte kan lämnas tillbaka, then `400`, inget sparas och `GET /settings` ger fortsatt `200`.
19. Given `force_data_json` med ett ensamt surrogat i en nyckel eller ett värde, when inställningarna sparas, then `400`, inget sparas och `GET /settings` ger fortsatt `200`.
20. Given ett ensamt surrogat i användarnamn eller lösenord, when `POST /auth/login` anropas oinloggad, then `422`.
21. Given en mall med tomt namn, when en annan mall ändras till tomt namn, then `400` "En mall med detta namn finns redan", och mallen är oförändrad.
22. Given syfte, adress, förare, regnr, mallnamn eller tokennamn med NUL-tecken (`"a\u0000b"`), when det skickas in, then `422` som pekar ut fältet, och inget sparas.
23. Given `vehicle` med NUL-tecken (`a%00b`), when `GET /trips`, CSV eller PDF hämtas, then `422`.
24. Given mallen `Kund`, when den byter namn till `kund`, then `200`. Given en mall med namnet `" "`, when namnet ändras till tomt och ingen annan mall har tomt namn, then `200`.
25. Given att Home Assistant svarar med ett `state` på hundratals siffror eller med extremt djupt nästlad JSON, when poll eller force anropas, then `502` och inget värde.
26. Given `HA_TOKEN` med blanksteg eller radbrytning före eller efter token, when poll eller force anropas, then trimmas den och anropet fungerar.

## Antaganden att verifiera

1. Ingen bil har en mätarställning över 10 000 000 km, och ingen behöver skicka in en negativ.
2. Ingen API-token behöver gälla längre än 36500 dagar.
3. En HA-token består alltid av utskrivbar ASCII.
4. Inget skript behöver `wait_seconds` över 120.
5. Ingen behöver längre fritext än 10 000 tecken. En redan sparad längre text kan läsas och exporteras, men måste kortas när posten sparas om.
6. Inget skript förlitar sig på att `year=0` i CSV ger alla år (utelämna `year` i stället).
7. Inget skript läser `input` eller `ctx` i ett `422`-svar.
8. `force_data_json` sparas nu utan escapning, så MariaDB-anslutningen måste använda `utf8mb4` (compose-filen anger det redan).

## Out of Scope

- PDF-export av mycket lång text och tecken utanför typsnittet (#21). Ett syfte inom 10 000 tecken kan alltså fortfarande fälla PDF:en.
- Webben (PR #31 är öppen).
- `NaN` och `inf` som redan sparats i Postgres (inte provat).
- Ett `ADMIN_PASSWORD` över 72 byte vid uppstart (ingen HTTP-indata).

## Further Notes

Utrullning: ny API-image, inget att uppgradera i databasen. README och CHANGELOG under `Unreleased` följer med i varje ticket.
