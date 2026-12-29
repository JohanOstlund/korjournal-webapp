# Risker, issue-20 (grillning, runda 1)

S = sannolikhet, K = konsekvens (L/M/H). Mätt 2026-12-29 på 69e2168 mot riktig API-process och MariaDB 11.

## Dagens beteende

| Indata | Svar |
|---|---|
| `NaN`, `Infinity`, `"nan"`, `"inf"`, `1e309` i mätarställning, sträcka (start, finish, create) och mallens sträcka | 500 (utom `distance_km` -Infinity: 400) |
| `start` -1e308 och `end` 1e308 (skillnaden blir oändlig) | 500 |
| 1e308 och -5 i mätarställning, -5 i mallens sträcka | 200, sparas |
| `0001-01-01T00:00:00+02:00`, `9999-12-31T23:00:00-02:00` | 500 |
| `0001-01-01T00:00:00` utan zon | 200, sparas; CSV visar `1;...;1-01-01` |
| export `year` -1, 9999, 10000, 20 siffror | 500 (csv och pdf) |
| export `year=0` | pdf 500; csv 200 med **alla** år |
| `expires_days` 3000000 och större | 500 |
| tokennamn 101 | 500 (100 emoji går) |
| för långt: `scope`, regnr (33), förare, mallnamn, mallens regnr, användarnamn, `ha_vehicle_reg`, entitet, force-domän och -tjänst, HA-URL och -token, syfte 70000 | 500 |
| lösenord över 72 byte: skapa användare, byta lösenord (bcrypt 5) | 500 (inloggning: 401) |
| ensamt surrogattecken (`\ud800`) i en sträng | 500 |
| fel typ med `NaN` i, t.ex. `vehicle_reg: NaN`, även oinloggad på `/auth/token` | 500 (422-svaret kan inte skrivas) |
| HA-token med å eller ’ | sparas 200; poll och force 500 |
| HA-token med radbrytning eller NUL | sparas 200; poll 502 |
| HA svarar `-1`, `-0.04` | 200, `-1.0` och `-0.0` |
| HA svarar `1e308` | 200 |
| `wait_seconds` enormt | 500, efter att HA redan anropats |

## Risker

| # | Risk | S/K | Hantering |
|---|---|---|---|
| R1 | Den uppenbara rättningen ger fortfarande 500: `FiniteFloat` avvisar `NaN`, men FastAPI ekar värdet i 422-svaret, som inte kan skrivas. Provat: `NaN` 500, `"nan"` 422. | H/M | Design (F1) + test med rå JSON |
| R2 | Bara issuets exempel rättas; syskonen ovan ger fortsatt 500. | H/L | F2 |
| R3 | **Sparade data:** nya gränser gör att en redan sparad rad inte går att avsluta, ändra, visa eller exportera (negativ eller enorm mätarställning, år 1). | M/H | F3 + test: raden läggs in före regeln (SQL mot testdatabasen) |
| R4 | **Sparade data:** en HA-token med å finns redan i databasen eller i `HA_TOKEN`. Kontroll bara vid sparning lämnar 500 vid poll. | H/L | F4 + test med token satt via `HA_TOKEN` och via SQL |
| R5 | Gräns för lösenord eller text räknad i tecken i stället för byte släpper igenom 500 (72 byte bcrypt, 65535 byte TEXT). | M/L | Test med flerbytestecken vid gränsen |
| R6 | En för snäv gräns avvisar riktiga värden: 0 km, mätare över 100 000 med decimal, 100 tecken tokennamn, å i syfte, `-0.0` från HA. | M/M | Varje avvisning testas i par med närmaste godtagna värde |
| R7 | Ett avvisat anrop har ändå ändrat något (fordon skapat, förra resans slut ifyllt, resa halvt ändrad). | L/M | Test: läs tillbaka efter 4xx |
| R8 | En gemensam felhanterare ändrar formen på dagens 400/422 som webben och skript läser. | L/M | Befintliga sviten + test av `detail[].loc` och `msg` |
| R9 | (#21) Längdgräns ensam rättar inte redan sparade långa rader: PDF för det året förblir 500. | H/L | F6 |
| R10 | (#21) Typsnitt ur värdmaskinen: test grönt lokalt, svarta rutor i imagen (`python:3.12-slim` har inga TTF). | M/L | F7 |

Indata till `entity_id` och HA-URL hör till en redan noterad punkt utanför repot; de ingår inte här.

## Frågor

| F | Till | Fråga | Rekommenderat svar |
|---|---|---|---|
| F1 | arkitekt | Hur blir 422 alltid skrivbart? | Ett gemensamt ställe: en hanterare för `RequestValidationError` som behåller `type`, `loc`, `msg` och utelämnar `input` och `ctx`; ändligt-tal-regeln i en gemensam typ. Surrogattecken avvisas på samma ställe. |
| F2 | PO | Gäller "aldrig 500" issuets exempel eller all indata av samma slag? | All indata i tabellen ovan. Kriterium: "inget av dessa ger 500", med båda ändar (år, datum, tal, längd). Strängar får kolumnens längd. |
| F3 | PO | Vilka tal och datum är rimliga, och gäller reglerna sparade rader? | Mätarställning och sträcka 0 till 10 000 000, även mallen (tar även backloggens övre gräns). Datum: avvisa bara det som inte går att räkna om (422), ingen årsgräns. Reglerna gäller det som skickas in, inte sparade värden: finish på en resa med udda sparad start ska gå. `PUT` som skickar tillbaka ett udda värde får 4xx som säger vilket fält. |
| F4 | PO | HA-token med å: fel vid sparning, vid användning eller båda? | Båda: 400 vid `PUT /settings` (inget i anropet sparas) och 400 med "token innehåller otillåtna tecken" vid poll och force, utan att HA anropas. Kontrollregel: utskrivbar ASCII. |
| F5 | PO | Negativt HA-värde: gränsfallen? | Råvärde `< 0` ger 502 (också `-0.04`); `-0.0` och `0` godtas som 0. Över 10 000 000: 502. Force likadant som poll. `wait_seconds` 0 till 120, annars 422 utan HA-anrop. `year` 1 till 9998, annars 422 (även `year=0` i csv, som i dag ger alla år). |
| F6 | PO | Tas #21 med, och hur? | Ja, liten. Bryt raden över sidor (`LongTable(..., splitInRow=1)`; provat: utan den `LayoutError`, med den går det). Ingen ny längdgräns för PDF:ens skull. Gränsen i dag är cirka 1400 tecken syfte (708 breda tecken), inte 6000. Kriterium även för lång adress och för rader som redan finns. |
| F7 | arkitekt | (#21) Varifrån kommer typsnittet? | DejaVu Sans incheckad under `api/app/` med licens, så att samma test bevisar det lokalt, i CI och i imagen. Reportlabs Vera räcker inte (saknar ź). Emoji lovas inte: kriteriet gäller latinska tecken ("Łódź"). |

## Sömmar och bevis

De tre befintliga sömmarna räcker: HTTP mot riktig API-process och MariaDB, låtsas-HA (visar också att HA inte anropats) och PDF-text via `pypdf`. Inga nya behövs. SQLite duger inte som bevis: längder kontrolleras inte där.

## Utanför sprinten, bra att veta

- `bcrypt>=4.0.0` är opinnad. Ett befintligt lösenord över 72 byte, hashat med bcrypt 4, ger 401 med bcrypt 5. Läst, inte provat mot bcrypt 4; driftens version inte kontrollerad.
- Postgres sparar `NaN` och `inf`; sådana rader skulle ge 500 i listan även efter rättningen. Inte provat.

## Ticket 01: acceptanstester (tester)

I `api/tests/test_resor.py`, avsnitten för issue #20. Täcker R1, R2 (resor, mallar, surrogat i alla indatamodeller), R3, R6, R7 och R8. Rött på 2a0ac2c: 120 av 203 (500, sparade värden, felsvarets form). Gröna mot en tillfällig provisorisk lösning (ej incheckad): 203 av 203. Längdgränser för token, konton och HA-inställningar hör till 02 och 03. PDF med lång text provas inte (#21).

## Ticket 01: utfall på a03722b (tester)

Godkänd. Prov mot riktig API-process och MariaDB 11: kriterium 1-7 och 20 håller, webbens anrop godtas, sparade udda värden går att avsluta, lista, exportera, ta bort och rätta. R1, R3, R6, R7 och R8 täckta för resor och mallar.

Kvar, fanns före sprinten (låg): `PUT /templates/{id}` med `"name": ""` när en annan mall redan har tomt namn ger 500 (unikhetsfel). Kontrollen hoppar över tomt namn. Webben kräver namn, så bara skript når dit.

## Ticket 02: acceptanstester (tester)

`test_export.py` (år), `test_behorighet.py` (giltighetstid, tokennamn, användarnamn, lösenord, gammal hash) och `test_resor.py` (NUL i alla indatamodeller, även HA; tomt mallnamn). Täcker kriterium 8-13 och 21-22, R5 (byte, inte tecken, även kapning mitt i ett å), R6 och R7.

Rött på 904d964: 76 av 374 i de tre filerna. Gröna mot en tillfällig provisorisk lösning i en kopia (ej incheckad): 374 av 374. Längdtesterna för token och användarnamn är gröna sedan 01; utan gränsen i en kopia blir alla 5 röda.

Provas inte: NUL i frågeparametern `vehicle` och i `force_data_json` (ingen strängtyp i en indatamodell; det senare sparas escapat). PostgreSQL provas inte, beviset är 422 mot MariaDB.

## Ticket 02: utfall på 89b733f (tester)

Godkänd. Prov mot riktig API-process och MariaDB 11 (engångsprov, 20 s): konton, API-token och mallar skapade med koden före ticketen och bcrypt 4.3.0 går att logga in med och använda med den nya koden och bcrypt 5.1.0 (lösenord på 12, 72, 80 och 101 byte; fel lösenord 401). En token med äldre giltighet över 36500 dagar gäller och listas. Export i båda ändar av `year` med resor år 1, 9998 och 9999: inga 5xx. R3, R5, R6 och R7 täckta för export, token och konton.

Kvar, fanns före sprinten (låg):
- Samtidiga anrop som skapar samma användare eller mall: ett ger 200, övriga 500 (unikhetsfel efter kontrollen).
- CSV och PDF skriver år före 1000 utan inledande nollor (`1-01-01`), och PDF:ens månadssumma grupperar då per dag.

## Ticket 03: utfall på be88d8f (tester)

Godkänd. Prov mot riktig API-process, MariaDB 11 och låtsas-HA (engångsprov, drygt 1 min): kriterium 14-19 håller. Redan sparade inställningar (token på 190 ASCII-tecken, escapad `force_data_json`) går att läsa, polla, forcera och spara om med webbens anrop. Felsvaren blir läsbar text i webbens `felText`. Alla djup på `force_data_json` 1-3975 ger 200 eller 400, och `GET /settings` 200 efteråt. Stickprov på 1, 2, 5, 6, 8-10, 12, 13, 22 och 23: oförändrade. R1, R3, R4, R6 och R7 täckta för Home Assistant. R5 (lösenord): bara hashar av minst 72 byte godtar tillägg efter byte 72, som `bcrypt` 4.

Kvar, fanns före sprinten (låg):
- HA som svarar med ett heltal på hundratals siffror som `state`, eller med extremt djupt nästlad JSON, ger 500 i poll och force. En riktig HA skickar `state` som text.
- Ett `force_data_json` med ensamt surrogat som sparats före ändringen ger fortfarande 500 på `GET /settings`, även när webben sparar med tom ruta. `{}` i rutan rensar det.
- `HA_TOKEN` med avslutande blanksteg ger 502 (radbrytning ger nu 400).
