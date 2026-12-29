# 01: README:s exempel fungerar som de står

**What to build:** Den som följer README får vägar, parametrar, inloggning och Home Assistant-exempel som fungerar mot API:t, och ett test håller dem så. Döda exempel och dokument är borttagna. Besluten står i `../spec.md`, raderna som ska rättas i `.team/issue-23/design.md`.

**Blocked by:** None (can start immediately). Kontrollera först om PR #28 är mergad (spec, Implementation Decisions).

**Status:** pågår

Dokument: README.md (vägar, parametrar, exempel, installation, felsökning, testavsnittet) och CHANGELOG.md. IMPROVEMENTS.md, exempelskriptet och Postman-samlingen borttagna. `.claude/commands/` genomsökt: inget behövdes (samma variabelnamn som förut).

Kriterierna med konkreta värden står i specen, numren hänvisar dit.

- [x] Testet finns, är rött mot dagens README och grönt efter rättningen (1-6)
- [x] README rättad enligt inventeringen, bara platshållare (1-5, 8)
- [x] Förbättringsdokumentet, exempelskriptet och Postman-samlingen borttagna (7)
- [x] CHANGELOG-rad under `[Unreleased]`
- [x] CI-jobben `api` och `web` gröna

## Manuell checklista (testaren)

Det `api/tests/test_readme.py` inte visar. Kontrolleras en gång, på den commit som ska granskas.

- [ ] (7) `ls IMPROVEMENTS.md scripts/populate_trips.sh postman` finner inget, och `git grep -niI 'IMPROVEMENTS\|populate_trips\|postman' -- ':!.team' ':!.scratch' ':!CHANGELOG.md'` är tom
- [ ] (8) `grep -n ACCESS_PEOPLE README.md` träffar; `grep -nwE 'PEOPLE|CORS_ORIGINS' README.md` är tom
- [ ] Inventeringens rader utan kriterium: JSON-kroppen nämns för HA-anropen, gränsen 500 för `GET /trips`, sessionstidens förval, SQLite-datan försvinner vid `docker compose down`, kolumnskriptet gäller bara MariaDB, versionslistan ersatt av länk till `CHANGELOG.md` (länken går till en fil som finns)
- [ ] Bara platshållare i diffen: ingen riktig token, adress, IP, regnr eller enhets-id
- [ ] Exporttabellen, felsökningsraderna om HA-integration och PDF samt `conftest.py` är orörda (så länge PR #28 är öppen)
- Provas inte: att Home Assistant tolkar YAML-exemplet som dokumentationen säger (antagande i specen)
