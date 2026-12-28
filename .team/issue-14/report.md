# Sprintrapport issue-14: testsvit för API:t

Kan mergas utan granskning: nej, releasenivån är major och ändringen rör behörigheter och CI.

**Deploya snart efter merge. Ägaren har en anteckning utanför repot att läsa före deploy.**

## Antaganden att verifiera

1. Små rättningar i produktkoden är välkomna, också att API:t nu avvisar ogiltiga värden. En äldre resa med slut före start måste rättas innan den kan sparas om.
2. Ingen egen automation räknar med att avsluta-resa godtar ett lägre slutvärde eller tid utan tidszon i lokal tid, eller att HA:s statuskod skickas vidare.
3. Driftens databas är skapad av API:t vid start plus handkörda ändringar. "Före migrationerna" är schemat från före 2025-10-12.
4. En användare med data ska inte kunna raderas tillsammans med datan.
5. Avrundningen av mätarställningar kan vänta, eftersom rättningen kräver `ALTER` mot driften.

## Vad som byggdes

| Ticket | Innehåll | Status |
|---|---|---|
| 01 | Testskelett, `scripts/test-api.sh`, CI-steg, resetester. Ogiltiga tider och mätarvärden ger 400, tider räknas om till UTC | klar |
| 02 | Behörighet och API-token. Att skapa token gav alltid 500 och fungerar nu. Radering av användare med data ger 409 | klar |
| 03 | CSV- och PDF-export. 0 visas, och specialtecken i fritext fäller inte PDF:en | klar |
| 04 | Home Assistant mot ett låtsas-HA. Fel ger 502 eller 504 | klar |
| 05 | Migrationer. `alembic upgrade head` gick inte att köra och gör det nu | klar |

## Verifiering

- CI-jobbet `api`, lokalt i Python 3.12 mot MariaDB 11: 137 gröna och 3 väntade fel (avrundningen, svensk tid i CSV och PDF).
- CI-jobbet `web`: bygget går igenom.
- Sviten tar drygt två minuter på en belastad maskin.
- Testerna fallerar när beteendet bryts, visat med en tillfällig mutation för var och en av issuets fem punkter.
- CI på GitHub i PR #24: `api` grön (3 min 28 s) och `web` grön (42 s).

## Dyrt att ändra

API:ts nya svar (400, 403, 409, 502, 504) är det som klienter nu möter. Besluten står i `dialog.md`.

## Öppet, utan eget förslag

Allt som bör göras finns som förslag nedan.

Dokument: README, CHANGELOG.

## Förslag att granska

- [#17](https://github.com/JohanOstlund/korjournal-webapp/issues/17) (ny, medel): Mätarställningar med decimaler avrundas från 100 000 km
- [#18](https://github.com/JohanOstlund/korjournal-webapp/issues/18) (ny, medel): Exporten räknar datum och år i UTC, inte svensk tid
- [#19](https://github.com/JohanOstlund/korjournal-webapp/issues/19) (ny, medel): Webben sparar en resa utan mätarställning när Home Assistant inte svarar
- [#20](https://github.com/JohanOstlund/korjournal-webapp/issues/20) (ny, låg): Orimliga värden ger 500
- [#21](https://github.com/JohanOstlund/korjournal-webapp/issues/21) (ny, låg): PDF:en faller på mycket lång text och saknar vissa tecken
- [#22](https://github.com/JohanOstlund/korjournal-webapp/issues/22) (ny, låg): En användare med data går inte att ta bort
- [#23](https://github.com/JohanOstlund/korjournal-webapp/issues/23) (ny, låg): README och IMPROVEMENTS.md stämmer inte med API:t

Sätt `ai-team` på det som ska byggas och stäng resten.

## Så justerar du

Ändra spec, tickets eller filerna i `.team/issue-14/`, eller skriv i `feedback.md`, och kör `/ai-team:sprint issue-14`.

## Release

- API:t avvisar nu orimliga resor: sluttid före eller lika med starttid, slutmätarställning under startvärdet och negativ sträcka.
- En äldre resa med slut före start måste rättas innan den kan sparas om.
- Tider med tidszon räknas om till UTC. Redan sparade resor ändras inte.
- Det går nu att skapa API-token. Giltigheten måste vara minst en dag, eller utelämnas.
- Att ta bort en användare med data ger ett besked i stället för ett serverfel, och inget raderas.
- CSV och PDF visar 0 i stället för tom ruta. `<`, `>` och `&` i fritext fäller inte längre PDF-exporten.
- Fel från Home Assistant ger 502 eller 504 med en förklaring.
- Ingen databasändring behövs. Uppgradera med `docker compose -f docker-compose.yml -f docker-compose.prod.yml pull` och sedan `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`.
