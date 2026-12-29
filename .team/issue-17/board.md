# Sprint issue-17

Uppdrag: `17 --paket 20,21 --i-bakgrunden`. GitHub-issue #17 "Mätarställningar med decimaler avrundas från 100 000 km" (`gh issue view 17 --comments`, inga kommentarer). Kandidater i paketet: #20 och #21.
Branch: `team/issue-17`
Tracker: lokal, `.scratch/issue-17/` (repot har ingen `docs/agents/issue-tracker.md`)
Paket: inget (#20 och #21 prövade och lämnade i kön, se dialog.md)
Allvar: medel, från ett förslag: kedjan stannar. #20 och #21 kommer också från förslag (låg).

## Verifiering (alla CI-jobb i `.github/workflows/ci.yml`, inga `paths`-filter)
- api: `cd api && pip install -r requirements-dev.txt && ../scripts/ci-smoke.sh && python -m pytest` mot MariaDB 11 (env enligt ci.yml, även `TEST_DATABASE_URL`; lokalt alternativ för sviten: `scripts/test-api.sh`)
- web: `cd web && npm ci && NEXT_PUBLIC_API_URL=/api npm run build` (Node 20, i docker: värden saknar node)

## Roster
| Roll | Agent-id |
|---|---|
| po | ada3929ad6dd0ce4b |
| architect | ae8f7c0c27140ae6f |
| tester | a9724e7ce9eb29af8 |
| developer | af983ecf1a25eb1ac |

## Körningar
- id 8b1caff7, startad 2026-12-29

## Läge
- förberedd: branch och teamyta skapade
- förfinad: spec och tickets i .scratch/issue-17/ (01, 02)
- ticket 01: klar
- ticket 02: klar
- avslutad 2026-12-29: rapport, lärdomar, PR

## Miljö
- Driftens API lyssnar på port 8080 här: kör `scripts/ci-smoke.sh` bara med en ledig `PORT` eller i containerblocket i `.team/issue-13/design.md`.
- Följ reglerna för testcontainrar i WORKING_AGREEMENT.md (namn `korjournal-issue17-*`). `korjournal-*`-containrar i drift rörs aldrig, inte heller driftens databas.
- Repot är publikt: ett nyfunnet säkerhetshål beskrivs aldrig i något som committas, utan i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-17.md`.
