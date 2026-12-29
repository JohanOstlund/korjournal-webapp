# Dialog sprint issue-20

## PO: grillning runda 1

### Beslutsträd
Vem: den som skriptar mot API:t eller klistrar in fel sak som HA-token. Bättre när löst: ett orimligt värde ger 400/422 med vad som är fel, och inget sparas.

- Omfattning
  - A. Issuets exempel (avgjort: alla)
    - A1. Övre gräns för km-värden (backloggen issue-17) (avgjort: ja)
      - gränsens värde (antagande)
    - A2. Andra textfält med fast kolumnbredd (front, arkitekt/testare mäter)
    - A3. #21 i samma PR (avgjort: nej)
    - A4. Webben (avgjort: rörs inte, PR #31 är öppen)
- Beteende
  - B1. Statuskod och form på felet (front, arkitekt)
  - B2. `year` (avgjort: 1-9998, samma i CSV och PDF, annars 422)
  - B3. `expires_days` (antagande: högst 36500)
  - B4. HA-token (avgjort: nekas när den sparas; redan sparad eller från `HA_TOKEN` ger 400 vid användning)
  - B5. Negativt HA-värde (avgjort: 502, inget värde)
  - B6. Redan sparade orimliga värden (front, testare)
- Uppdelning (väntar på A2, B1): 01 km-värden, 02 tider/år/tokens, 03 Home Assistant

### Front
| Fråga | Till | Rekommenderat svar |
|---|---|---|
| Blir FastAPI:s vanliga 422 en 500 när felsvaret ekar `nan`/`inf`? | arkitekt | Mät först. I så fall en gemensam felhanterare som utelämnar eller textar det avvisade värdet |
| Var läggs reglerna? | arkitekt | I indatamodellerna (gemensamma typer), 422. Befintliga 400 i resevalideringen ändras inte |
| Vilka andra indata ger 500 mot MariaDB (`scope`, `vehicle_reg`, `driver_name`, mallnamn, användarnamn, HA-fält)? | testare | Mät mot riktig MariaDB. Fält med fast kolumnbredd får samma längd som gräns, i den här sprinten |
| Vad händer med redan sparade orimliga värden vid läsning, export och redigering? | testare | Läsning och export ska fungera som förut. Redigering får kräva att värdet rättas |

### Antaganden (människans frågor)
- Mätarställning och sträcka får vara högst 9 999 999 km, och mätarställning inte negativ.
- En API-token behöver aldrig gälla längre än 36500 dagar.
- En HA-token består bara av ASCII-tecken.
- #21 får vänta till en egen sprint.

### #21
Tas inte med. Annan del av koden (PDF-renderingen, typsnitt och image, inte indatavalideringen), egna vägval (radbrytning eller längdgräns, val och licens för typsnitt) och annan sorts bevis. Det gör PR:en svårare att granska.

## Paketet (facilitator, efter runda 1)
#21 tas inte med. PO (äger omfattningen) och arkitekten säger nej: annan del av koden (PDF-rendering, typsnitt, imagen) och annat slags bevis. Testaren föreslog ja, eftersom rättningen är liten. #21 ligger kvar i kön.
Arkitekten rapporterade ett kommando med `docker exec` mot driftens container; behörighetskontrollen stoppade det innan något kördes.

## PO: beslut runda 2
| Fråga | Beslut |
|---|---|
| a, e. Gäller "aldrig 500" all indata av samma slag? | Ja, allt i testarens tabell och arkitektens lista, båda ändar. Strängar får kolumnens längd, lösenord 72 byte |
| b. Gränser | 0 till 10 000 000 (ersätter mitt 9 999 999; arkitektens `MAX_KM` ändras), även mallen. Ingen årsgräns på resor. Reglerna gäller det som skickas in |
| c. HA-token | Utskrivbar ASCII, `400` både vid sparning och användning |
| d. HA-värde, `year`, `wait_seconds` | Råvärde under 0 eller över max ger 502; `-0.0` och 0 godtas. `year` 1-9998, även `year=0` i CSV |
| f. Lösenord över 72 byte | `400` eller `422` när det sätts |
| g. Konton med långt lösenord hashat med bcrypt 4 | Tas med i ticket 2. Sprintens utrullning bygger en ny API-image, som annars kan ge bcrypt 5 och stänga ute ett sådant konto. Ändringen är några rader i samma ämne |
| h. Fritext och `wait_seconds` | Fritext 10 000 tecken. `wait_seconds` 0-120: standard är 35 och anropet väntar redan på Home Assistant utöver det, så 300 köper inget |

Valt bort: #21, webben, `NaN` redan sparat i Postgres, `ADMIN_PASSWORD` över 72 byte vid uppstart (kandidat för backloggen).
Spec: `.scratch/issue-20/spec.md`. Tickets 01-03, 02 och 03 blockeras av 01.

## Arkitekt: svar om ensamt surrogattecken
Din rekommendation håller, och ingen egen kontroll behövs: `max_length` räcker för att Pydantic ska neka tecknet med 422, medan en ren `str` släpper igenom det (kört). Regeln blir att ingen indatamodell har kvar en ren `str`, även inloggning, lösenord och HA-hämtning. Undantag: `force_data_json` är en `dict` och får en egen kontroll i `put_settings`, 400 (ticket 03). Utan den ger `GET /settings` 500 efter sparandet (kört). `design.md` D2 är uppdaterad, liksom `MAX_KM` 10 000 000, `wait_seconds` 0-120 och lösenorden.

PO: arkitektens tillägg godkänt (surrogat i `force_data_json` ger 400; ingen indatamodell behåller ren `str`). Kriterium 19 (ticket 03) och 20 (ticket 01).

PO: ticket 01 godkänd (bevis på a03722b). Båda fynden som fanns före diffen rättas i ticket 02 (kriterium 21-22): båda är 500 från indata och små. PostgreSQL-fallet är inte provat; beviset är 422 mot MariaDB. NUL i HA-token ger därmed 422 (kriterium 14 ändrat).

PO: demo ticket 02, inte godkänd än. Båda granskarens förslag tas med (kriterium 23-24): `vehicle` är indata av samma slag, och `" "` till tomt mallnamn gick att spara före ticket 02. Arkitektens backloggrad för (2) väljs därmed bort.
Lösenord över 10 000 tecken ger 422 i stället för 400: ingen ändring i README, kriterium 12 tillåter båda.
Till backloggen vid avslut (låg, fanns före): samtidiga skapanden av samma användarnamn eller mallnamn ger 500; år före 1000 skrivs som `1-01-01` i CSV och PDF, och PDF:ens månadssumma grupperar då per dag.

PO: avslut förberett. Kriterium 18 utökat, 25-26 tillagda (ticket 03, väntar på slutverifiering). Inga nya issues: inget högt fynd, inget eget fel kvar, inget ogjort. Fem låga rader i `docs/backlog/issue-20.md`.

### Förslag till kommentar på #21
Mätt under arbetet med #20, inget av det är ändrat:
- Gränsen i dag är ungefär 1400 tecken syfte (708 breda tecken), inte 6000. API:t tillåter nu högst 10 000 tecken i fritext, så PDF:en kan fortfarande falla.
- `splitInRow=1` på `LongTable` gav `200` för 6000 tecken (5 sidor). Det hjälper även rader som redan är sparade, vilket en längdgräns inte gör.
- DejaVu Sans visar "Łódź" men inte emoji. Typsnittsfilen måste följa med i imagen (`python:3.12-slim` har inga TTF-typsnitt).

## Retro (facilitator)
PO:s svar om vad som bromsade och hjälpte står i PO:s avslutsrapport: kriterier som fick rättas under bygget (kolumnlängd inte kontrollerad) bromsade, testarens mätning mot MariaDB före specen hjälpte. Övriga roller tillfrågades inte särskilt; lärdomarna är tagna ur deras rapporter.
En kvarlämnad testserver (uvicorn ur jobbets venv, i sprintens worktree) stoppades av facilitatorn.
