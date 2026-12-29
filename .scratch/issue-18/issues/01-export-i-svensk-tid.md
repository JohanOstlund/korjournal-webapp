# 01: Exporten följer resdatum i svensk tid

**What to build:** CSV och PDF väljer, daterar och summerar resor efter resdatum i svensk tid, och PDF utan år ger innevarande svenska år. Se specens Acceptanskriterier.

**Blocked by:** None (can start immediately)

**Status:** klar

- [x] Nyår: 2025-01-01 00:30 finns i 2025 (datum och År rätt), inte i 2024.
- [x] Nyårsafton: 2024-12-31 23:30 finns i 2024, inte i 2025.
- [x] Sommartid: 2025-07-01 00:30 får 2025-07-01, 2025-06-30 23:30 får 2025-06-30.
- [x] Resan 1 juli 00:30 (7 km) står i månadssumman för 2025-07, inte 2025-06.
- [x] CSV utan år ger alla år med svenska datum och År.
- [x] PDF utan år räknar året i svensk tid vid varje anrop.
- [x] `year=1` ger som före: CSV 200 med bara rubriker, PDF 404.
- [x] Xfail-märket för svensk tid borta och testet grönt. Xfail för avrundade mätarställningar (#17) står kvar.
- [x] Byggd API-image har tidszonsdata.
- [x] README (exportavsnittet, raden "PDF kräver year") och CHANGELOG (`Fixed` och `Notes`) uppdaterade. `Notes` säger också att sidan Milersättning fortfarande räknar i UTC.

Dokument: README (avsnittet Export: svensk tid och förvalt år; felsökningsraden "PDF kräver year" borttagen), CHANGELOG (`Fixed` och `Notes`).

Verifiering (developer): `scripts/test-api.sh` 167 gröna, 1 xfail (#17); `ci-smoke.sh` OK; webbygget i docker exit 0; byggd API-image har `Europe/Stockholm` och räknar om rätt vid nyår och 1 juli.

## Verifiering (tester)

Kod: `a6170a4` (senare commits på branchen ändrar ingen kod). 2026-12-29. Kommandona står i `.team/issue-18/design.md`.

| Kontroll | Resultat |
|---|---|
| `scripts/test-api.sh` | 167 gröna, 1 xfail (#17), 2 min 36 s |
| `ci-smoke.sh` i `python:3.12` | OK |
| `npm ci && npm run build` i `node:20-alpine` | exit 0 |
| Byggd image | utvecklarens engångsprov, inte omkört |

Kriterierna: de första åtta visas av testerna i `api/tests/test_export.py`, imagen av utvecklarens prov, dokumenten är lästa i diffen.

Utforskat mot riktig API-process och MariaDB, före (`d6d4ee7`) och efter:

- Resa över nyårsnatten hör till startdagen. Vår- och höstomställningen, naiva tider vid årsgränsen och filter på regnr stämmer.
- `year` = 0, 2, 9999, 10000, -1, 10^20, text och tomt svarar likadant före och efter.
- **Avvikelse:** en resa med start 9999-12-31 från 23:00 UTC gör att CSV utan `year` svarar 500 (före: 200). Återskapa: `POST /trips` med `started_at` `9999-12-31T23:30:00Z` och `ended_at` `9999-12-31T23:40:00Z`, sedan `GET /exports/journal.csv`. PDF utan år och export av andra år påverkas inte, och resan går att ta bort.


Rättning efter granskningen (developer): en resa 9999-12-31 från 23:00 UTC gav 500 i CSV utan år (testarens avvikelse ovan). Nu 200 med datum 9999-12-31, med test i `test_export.py`. Sviten 168 gröna, 1 xfail (#17); `ci-smoke.sh` OK. Webbygget och imageprovet är inte omkörda (ingen ändring i `web/` eller beroenden).

### Omverifiering efter rättningen av 9999-fallet

Commit `70dd36d`, 2026-12-29, kommandon som ovan.

- `scripts/test-api.sh`: 168 gröna, 1 xfail (#17), 2 min 41 s. `ci-smoke.sh`: OK. Webben är oförändrad och byggdes inte om.
- Fallet mot riktig API-process och MariaDB (start 9999-12-31 kl. 23:00 och 23:30 UTC): CSV utan år svarar 200 och visar 9999-12-31. Avvikelsen ovan är rättad. `year=9999` svarar 500 som före sprinten (#20).

## Godkänd (PO)

Alla kriterier visade på `70dd36d`.

Förslag till backloggen: `docs/backlog/issue-18.md`.
