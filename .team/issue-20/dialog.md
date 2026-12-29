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
