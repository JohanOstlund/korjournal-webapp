# Sprint issue-20

Uppdrag: `20 --paket 21 --i-bakgrunden`. GitHub-issue #20 "Orimliga värden ger 500 i stället för ett begripligt fel" (`gh issue view 20 --comments`, inga kommentarer). Kandidat i paketet: #21.
Branch: `team/issue-20`
Tracker: lokal, `.scratch/issue-20/` (repot har ingen `docs/agents/issue-tracker.md`)
Allvar: låg, från ett förslag: kedjan stannar.
Paket: inget (#21 prövat och lämnat i kön, se dialog.md)

## Verifiering (alla CI-jobb i `.github/workflows/ci.yml`, inga `paths`-filter)
- api: `cd api && pip install -r requirements-dev.txt && ../scripts/ci-smoke.sh && python -m pytest` mot MariaDB 11 (env enligt ci.yml, även `TEST_DATABASE_URL`; lokalt alternativ för sviten: `scripts/test-api.sh`)
- web: `cd web && npm ci && NEXT_PUBLIC_API_URL=/api npm run build` (Node 20, i docker: värden saknar node)
- lokal svit: `NAMN=korjournal-issue20-svit TIDSGRANS=900 PYTHON=<venv>/bin/python scripts/test-api.sh` (tog 6 min 35 s på belastad dator)

## Roster
| Roll | Agent-id |
|---|---|
| po | a35af85e572413751 |
| architect | ae3feaaaf683efb82 |
| tester | a764f47b193651854 |
| developer | a8060c37a0a786b8f |
| reviewer (01) | ac30d39814a3d8366 |

## Körningar
- id a0497bce, startad 2026-12-29

## Läge
- förberedd: branch och teamyta skapade
- förfining: runda 1 (po, arkitekt, testare)
- förfinad: spec och tickets i .scratch/issue-20/ (01, 02, 03)
- ticket 01: klar
- origin/main (PR #31) inslagen i sprintens branch
- ticket 02: klar
- ticket 03: klar
- slutverifiering på 28d31b1: 551 gröna, ci-smoke OK
- avslutad 2026-12-29: rapport, lärdomar, PR

## Miljö
- Driftens API lyssnar på port 8080 här: kör `scripts/ci-smoke.sh` bara med en ledig `PORT`.
- Följ reglerna för testcontainrar i WORKING_AGREEMENT.md (namn `korjournal-issue20-*`). `korjournal-*`-containrar i drift rörs aldrig, inte heller driftens databas.
- Repot är publikt: ett nyfunnet säkerhetshål beskrivs aldrig i något som committas, utan i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-20.md`.
- `/tmp` är en delad RAM-disk: lägg venv, byggen och kopior i `$CLAUDE_JOB_DIR/tmp` eller `~/.cache`.
