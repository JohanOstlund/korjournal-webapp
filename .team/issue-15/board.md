# Sprint issue-15

Uppdrag: GitHub-issue #15 "Uppgradera Next.js till en underhållen major-version (15.5 eller 16)" (`gh issue view 15 --json title,body,comments,labels`).
Branch: `team/issue-15`
Tracker: lokal, `.scratch/issue-15/` (repot har ingen `docs/agents/issue-tracker.md`)
Parallell sprint: #14 (testsvit för API:t), branch `team/issue-14`, pågår.

## Verifiering (alla CI-jobb i `.github/workflows/ci.yml`, inga `paths`-filter)
- api: `cd api && pip install -r requirements-dev.txt && ../scripts/ci-smoke.sh && python -m pytest` mot MariaDB 11 (env enligt ci.yml, även `TEST_DATABASE_URL`; lokalt alternativ för sviten: `scripts/test-api.sh`)
- web: `cd web && npm ci && NEXT_PUBLIC_API_URL=/api npm run build` (Node 20)
- issuets egna: `npm audit --omit=dev`, `docker build web`, imagen startar
- Färdiga docker-kommandon: `.team/issue-13/design.md`, prov: `.team/issue-13/prov/kor.sh`

## Roster
| Roll | Agent-id |
|---|---|
| po | a61b1d90de6f37d42 |
| architect | ac775fdd2e0eb4fb1 |
| tester | acf2b861d3c76de1b |
| developer | adaf9ab9d5ebf19c1 |
| reviewer (01) | a4f9569901e472d6a |

## Körningar
- id 0dd855b8, startad 2026-12-28

## Läge
- förberedd: branch och teamyta skapade
- förfinad: spec och ticket 01 i .scratch/issue-15/ (084f04a)
- ticket 01: klar, verifierad på cbc3af2 efter merge av main
- avslutad 2026-12-28T20:27+01:00: rapport, lärdomar, PR

## Miljö
- Värden har inte node/npm: kör dem i docker. Följ reglerna för testcontainrar i WORKING_AGREEMENT.md (namn `korjournal-issue15-*`, `--rm`, minnesgräns, inga fasta portar). Andra tjänster på maskinen rörs inte; `korjournal-*`-containrar i drift rörs aldrig.
- Repot är publikt: ett nyfunnet säkerhetshål i appen beskrivs aldrig i något som committas, utan i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-15.md`.

## Acceptansprov ticket 01
- `a3513e6`: `.team/issue-15/prov/kor.sh`, baslinje 71 kontroller, 11 röda (9 väntade, 2 = krit. 10), 128 s. Detaljer i ticketen.
