# Sprint issue-19

Uppdrag: `19 --paket 20,21 --i-bakgrunden`. GitHub-issue #19 "Webben ska inte spara en resa utan mätarställning när Home Assistant inte svarar" (`gh issue view 19`, inga kommentarer). Kandidater i paketet: #20 och #21.
Branch: `team/issue-19` (worktree `.claude/worktrees/ai-team-issue-19`)
Tracker: lokal, `.scratch/issue-19/` (repot har ingen `docs/agents/issue-tracker.md`)
Paket: inget (#20 och #21 prövade av PO och arkitekt och lämnade i kön, se dialog.md)
Allvar: medel, från ett förslag: kedjan stannar. #20 och #21 kommer också från förslag (låg).

## Verifiering (alla CI-jobb i `.github/workflows/ci.yml`, inga `paths`-filter)
- api: `cd api && pip install -r requirements-dev.txt && ../scripts/ci-smoke.sh && python -m pytest` mot MariaDB 11 (env enligt ci.yml, även `TEST_DATABASE_URL`; lokalt alternativ för sviten: `scripts/test-api.sh`; `ci-smoke.sh` alltid med ledig `PORT`, 8080 är driftens)
- web: `cd web && npm ci && NEXT_PUBLIC_API_URL=/api npm run build` (Node 20, i docker: värden saknar node)

## Roster
| Roll | Agent-id |
|---|---|
| po | abcad42ba1be61d61 |
| architect | a31f0db724299262f |
| tester | a9c0914dd189fc2e9 |
| developer | af418d759d738dfdf |

## Körningar
- id a3ec8d73, startad 2026-12-29

## Läge
- förberedd: branch och teamyta skapade
- förfinad: spec och tickets i .scratch/issue-19/ (01, 02)
- ticket 01: klar
- ticket 02: klar
- avslutad 2026-12-29: rapport, lärdomar, PR
- acceptansprov 01: 0be8ceb, `.team/issue-19/prov/kor.sh`, 56 s utan bygge, rött mot nuläget (16 av 21)

## Miljö
- Testcontainrar enligt WORKING_AGREEMENT.md, namn `korjournal-issue19-*`. `korjournal-*`-containrar i drift rörs aldrig, inte heller driftens databas.
- Repot är publikt: ett nyfunnet säkerhetshål beskrivs aldrig i något som committas, utan i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-19.md`.
- Webbläsarprov: utgå från `.team/issue-15/prov/` och `.team/issue-23/prov/`.
