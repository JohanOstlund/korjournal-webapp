# Sprint issue-23

Uppdrag: GitHub-issue #23 "README och IMPROVEMENTS.md stämmer inte med API:t" (`gh issue view 23 --comments`). Kommentaren lägger till `scripts/populate_trips.sh`.
Branch: `team/issue-23`
Tracker: lokal, `.scratch/issue-23/` (repot har ingen `docs/agents/issue-tracker.md`)
Allvar: låg (rad i issuet från teamet): kedjan stannar, bara höga fynd, egna fel och oklar del av uppdraget blir issues.
Utanför: `make migrate` (eget issue om avrundade mätarställningar).

## Verifiering (alla CI-jobb i `.github/workflows/ci.yml`, inga `paths`-filter)
- api: `cd api && pip install -r requirements-dev.txt && ../scripts/ci-smoke.sh && python -m pytest` mot MariaDB 11 (env enligt ci.yml, även `TEST_DATABASE_URL`; lokalt alternativ för sviten: `scripts/test-api.sh`)
- web: `cd web && npm ci && NEXT_PUBLIC_API_URL=/api npm run build` (Node 20, i docker: värden saknar node)

## Roster
| Roll | Agent-id |
|---|---|
| po | a5f503ba34f7486ad |
| architect | aece3b47600559f53 |
| tester | a10faf7245bfed49c |
| developer | aaef8839819b105cd |

## Körningar
- id 0426ece9, startad 2026-12-29

## Läge
- förberedd: branch och teamyta skapade
- förfinad: spec och ticket 01 i .scratch/issue-23/ (8640031)
- ticket 01: klar
- avslutad 2026-12-29: rapport, lärdomar, PR

## Miljö
- Följ reglerna för testcontainrar i WORKING_AGREEMENT.md (namn `korjournal-issue23-*`). `korjournal-*`-containrar i drift rörs aldrig, och exempel körs aldrig mot driften.
- Repot är publikt: ett nyfunnet säkerhetshål beskrivs aldrig i något som committas, utan i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-23.md`.

Kommandon för verifieringen, även webbygget i docker: `design.md` avsnitt 5.
