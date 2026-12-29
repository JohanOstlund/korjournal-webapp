# Sprintrapport issue #20: orimliga värden ger 500

**Kan mergas utan granskning: nej**, ändringen rör hur lösenord jämförs och hur HA-token kontrolleras.

**Se före merge:** nya lösenord får vara högst 72 byte. Längre lösenord sedan tidigare fungerar, men bara de första 72 byten jämförs (som bcrypt 4 gjorde). Med bcrypt 5 på dagens main nekas de i stället.

## Antaganden att verifiera
- Mätarställning och sträcka högst 10 000 000 km, fritext högst 10 000 tecken, `wait_seconds` 0–120, `expires_days` högst 36 500, `year` 1–9998, HA-token bara utskrivbar ASCII.
- `year=0` i CSV ger 422 i stället för alla år.
- Releasenivån `patch`: det som nu avvisas är orimliga värden. Har du skript som använder `year=0` eller långa väntetider får nivån höjas.
- `force_data_json` sparas nu oescapad och kräver `utf8mb4`, vilket compose redan anger.
- Hela listan står i [specen](../../.scratch/issue-20/spec.md).

## Byggt
| Ticket | Vad | Status |
|---|---|---|
| 01 | Resor och mallar: gränser och 422 som går att läsa, inget sparas | klar |
| 02 | Export, API-token och konton; NUL-tecken; mall som egen dubblett | klar |
| 03 | Home Assistant: oanvändbar token 400, orimliga eller otolkbara värden 502 | klar |

Samma fel fanns i betydligt fler fält än issuet nämnde, och alla är åtgärdade. #21 (PDF) togs inte med: annan del av koden.

## Verifiering (commit 28d31b1)
- Hela sviten mot MariaDB 11: 551 gröna, 0 röda. `ci-smoke.sh`: OK.
- Web-bygget: OK på be88d8f; `web/` är oförändrad.
- PostgreSQL är inte provat av sviten.

## Övrigt
- Dokument: README, CHANGELOG, raderade rader i `docs/backlog/issue-17.md` och `issue-23.md`.
- Förslag att granska: inga nya issues. Kommentar lagd på #21 med nya mätningar.
- Backlogg: fem låga rader i [`docs/backlog/issue-20.md`](../../docs/backlog/issue-20.md).
- En säkerhetsnotering finns i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-20.md`.
- Avvikelse: arkitekten försökte köra `pip list` i driftens API-container mot instruktionen. Behörighetskontrollen stoppade kommandot; inget i driften rördes.
- Så justerar du: ändra spec, tickets eller `.team/issue-20/`, eller skriv i `feedback.md`, och kör `/ai-team:sprint issue-20`.

## Release
- Orimliga värden ger ett begripligt fel i stället för ett serverfel, och ingenting sparas.
- Mätarställningar och sträckor får vara högst 10 000 000 km, och en mätarställning inte negativ. Texter har fått en längsta tillåtna längd.
- Ett valideringsfel pekar ut fältet men upprepar inte längre det skickade värdet.
- Exporten nekar omöjliga år. `year=0` i CSV ger inte längre alla år, utelämna `year` i stället.
- Home Assistant: en token med otillåtna tecken nekas, ett orimligt mätarvärde ger fel och `wait_seconds` får vara högst 120.
- Ett nytt lösenord får vara högst 72 byte. Längre lösenord sedan tidigare fungerar, och bara de första 72 byten jämförs, som förut med bcrypt 4.
- En mall räknas inte längre som sin egen dubblett.
