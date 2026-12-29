# Sprint issue-18

Uppdrag: GitHub-issue #18 "Exporten ska följa svensk tid och svenskt år" (`gh issue view 18 --json title,body,comments,labels`).
Paketkandidat: #23 (README och IMPROVEMENTS.md), avgörs i förfiningen.
Branch: `team/issue-18`
Tracker: lokal, `.scratch/issue-18/` (repot har ingen `docs/agents/issue-tracker.md`)

## Verifiering (alla CI-jobb i `.github/workflows/ci.yml`)
(fylls i av arkitekten i design.md)

## Roster
| Roll | Agent-id |
|---|---|
| po | a390f605895f47904 |
| architect | a98f7f047e080b125 |
| tester | af5bc3d6777e7077c |

## Körningar
- id 94bbf527, startad 2026-12-29

## Miljö
- Värden har inte node/npm: kör dem i docker. Testcontainrar enligt WORKING_AGREEMENT.md (namn `korjournal-issue18-*`, `--rm`, minnesgräns, inga fasta portar). `korjournal-*`-containrar i drift rörs aldrig.
- Repot är publikt: ett nyfunnet säkerhetshål beskrivs aldrig i något som committas, utan i `~/.local/state/ai-team/sakerhet/korjournal-webapp-issue-18.md`.
- `/tmp` är delad RAM-disk: lägg venv och kopior i `~/.cache` eller jobbets tmp-mapp.

## Läge
- förberedd: branch och teamyta skapade
- runda 1: design.md, risks.md, beslutsträd; paket #23 nej
- förfinad: spec och ticket 01 i .scratch/issue-18/
- ticket 01: pågår (testaren skriver röda tester)
