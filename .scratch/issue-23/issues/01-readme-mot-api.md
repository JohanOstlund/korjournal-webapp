# 01: README:s exempel fungerar som de står

**What to build:** Den som följer README får vägar, parametrar, inloggning och Home Assistant-exempel som fungerar mot API:t, och ett test håller dem så. Döda exempel och dokument är borttagna. Besluten står i `../spec.md`, raderna som ska rättas i `.team/issue-23/design.md`.

**Blocked by:** None (can start immediately). Kontrollera först om PR #28 är mergad (spec, Implementation Decisions).

**Status:** öppen

Kriterierna med konkreta värden står i specen, numren hänvisar dit.

- [ ] Testet finns, är rött mot dagens README och grönt efter rättningen (1-6)
- [ ] README rättad enligt inventeringen, bara platshållare (1-5, 8)
- [ ] Förbättringsdokumentet, exempelskriptet och Postman-samlingen borttagna (7)
- [ ] CHANGELOG-rad under `[Unreleased]`
- [ ] CI-jobben `api` och `web` gröna
