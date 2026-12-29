# Sprint issue-21

Uppdrag: `21 --i-bakgrunden`. GitHub-issue #21 "PDF-exporten faller på mycket lång text och visar inte alla tecken" (`gh issue view 21 --comments`; en kommentar med mätningar från #20).
Branch: `team/issue-21` (worktree `.claude/worktrees/ai-team-issue-21`)
Tracker: lokal, `.scratch/issue-21/` (repot har ingen `docs/agents/issue-tracker.md`)
Allvar: låg, från ett förslag: kedjan stannar.
Öppen PR i samma repo: #32 (`team/issue-20`, rör `api/app/main.py`, inte `pdf.py`; lägger längdgräns 10 000 tecken på fritext).

## Verifiering (alla CI-jobb i `.github/workflows/ci.yml`, inga `paths`-filter)
- api: `cd api && pip install -r requirements-dev.txt && ../scripts/ci-smoke.sh && python -m pytest` mot MariaDB 11 (env enligt ci.yml, även `TEST_DATABASE_URL`; lokalt alternativ för sviten: `scripts/test-api.sh`; `ci-smoke.sh` alltid med ledig `PORT`, 8080 är driftens)
- web: `cd web && npm ci && NEXT_PUBLIC_API_URL=/api npm run build` (Node 20, i docker: värden saknar node)

## Roster
| Roll | Agent-id |
|---|---|
| po | ac7890ed2e4d51ee6 |
| architect | a776508c420727bfa |
| tester | a5117bddd62d39215 |
| developer | ae67d6548b463f8fb |

## Körningar
- id 91e9a8e8, startad 2026-12-29

## Läge
- förberedd: branch och teamyta skapade
- förfinad: spec och tickets i .scratch/issue-21/ (01, 02)
- ticket 01: klar
- ticket 02: klar
- avslutad 2026-12-29: rapport, lärdomar, PR

## Miljö
- Testcontainrar enligt WORKING_AGREEMENT.md, namn `korjournal-issue21-*`. `korjournal-*`-containrar i drift rörs aldrig, inte heller driftens databas.
- Repot är publikt: ett nyfunnet säkerhetshål beskrivs aldrig i något som committas, utan i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-21.md`.
- `/tmp` är en delad tmpfs: lägg venv, kopior och provbyggen i `/home/johan/.claude/jobs/91e9a8e8/tmp` eller `~/.cache`.

Senaste körning: 2026-12-29T16:51:31Z
