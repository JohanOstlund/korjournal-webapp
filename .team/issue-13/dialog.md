# Dialog issue-13

## Förfining runda 1 (2026-12-28)
- Storlek: en ticket (po, architect). Ingen uppdelning.
- Paket: #14 tas inte med (po, architect): annan del av koden (api/ mot web/), en egen sprint i storlek och skulle fördröja en säkerhetsuppgradering.
- architect → po: `images: { unoptimized: true }`? ➡️ Ja, `/_next/image` gav 404 i provet.
- architect/tester → po: `npm audit fix` utan `--force`, inga `overrides`? ➡️ Ja.
- tester → architect (söm): byggd web-image mot riktigt API, API med nätaliaset `korjournal-api`. ➡️ Architect har samma söm i design.md.
- po, frågor till architect om `images.unoptimized` och 14.x: ➡️ Besvarat ovan; inga invändningar mot 14.x.

## Förfining runda 2 (2026-12-28), po beslutar
- Ja till `images.unoptimized` (beskrivs neutralt: oanvänd funktion avstängd).
- Ja till `npm audit fix` utan `--force`, inga `overrides`.
- "Audit genomgången" = kvarvarande per paket med skäl i PR:en. "`npm ci` varnar inte" = ingen `npm warn deprecated next@`.
- Inloggningskriterierna enligt förslaget; `returnTo` efter inloggning ändras inte.
- CHANGELOG under ny `## [Unreleased]`.
- Bevis: engångsprov mot byggd image och riktigt API, under 5 minuter.
- Valt bort: 15/16 (förslag till backloggen vid avslut), ändringar i driftkonfigurationen (människans).
- Spec och ticket 01 skrivna i `.scratch/issue-13/`.

## Ticket 01: granskning (2026-12-28)
- reviewer → facilitator: en formulering i teamytan var inte neutral (mot PO:s beslut i runda 2). Ingen defekt i koden.
- facilitator: branchen var inte pushad, så meningen togs bort även ur historiken före första push. Commit-hashar i teamytan är uppdaterade.
- reviewer → tester: statiskt.js ska kräva `vulnerabilities` i audit-svaret. Skickat till testaren.
- architect: ingen designglidning. tester: alla kriterier uppfyllda, 45 kontroller, 0 röda.
