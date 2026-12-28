# Sprint issue-13

Uppdrag: GitHub-issue #13 "Uppgradera Next.js till senaste 14.2.x" (`gh issue view 13`).
Paket: inget (#14 valdes bort, se dialog.md)
Branch: `team/issue-13`
Tracker: lokal, `.scratch/issue-13/` (repot har ingen `docs/agents/issue-tracker.md`)

## Verifiering (alla CI-jobb i `.github/workflows/ci.yml`, inga `paths`-filter)
- api: `cd api && pip install -r requirements.txt && ../scripts/ci-smoke.sh` mot MariaDB 11 (env enligt ci.yml)
- web: `cd web && npm ci && NEXT_PUBLIC_API_URL=/api npm run build` (Node 20)
- issuets egna: `npm audit --omit=dev`, `docker build web`, imagen startar

## Roster
| Roll | Agent-id |
|---|---|
| po | a0002ddb879bc43ba |
| architect | a6ca8be13a0160780 |
| tester | a1fdd73d6affd8c81 |

## Körningar
- id 18e969c0, startad 2026-12-28

## Läge
- förberedd: branch och teamyta skapade
- förfinad: spec och ticket 01 i .scratch/issue-13/ (0f0e7bd)
- ticket 01: acceptansprov klart, baslinje 7 röda av 43, provtid 35 s (`prov/kor.sh`)

## Miljö
- Värden har inte node/npm: kör dem i docker (`node:20-alpine`, som Dockerfile och CI). Följ reglerna för testcontainrar i WORKING_AGREEMENT.md (namn `korjournal-issue13-*`, `--rm`, minnesgräns, inga fasta portar). Andra tjänster på maskinen rörs inte; `korjournal-*`-containrar i drift rörs aldrig.
- Repot är publikt: ett nyfunnet säkerhetshål i appen beskrivs aldrig i något som committas, utan i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-13.md`.
