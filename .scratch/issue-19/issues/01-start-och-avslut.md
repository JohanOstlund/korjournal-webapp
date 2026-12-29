# 01: Start och avslut sparar inget utan mätarställning i tysthet

**What to build:** Start och avslut stoppar och ber om värdet när det varken är ifyllt eller går att hämta, fälten hör till en resa, och hämtningen hinner bli klar. Se specens Acceptanskriterier. Bygg avslut med HA-fel först.

**Blocked by:** None (can start immediately)

**Status:** klar

**Dokument:** README.md (Bilar utan Home Assistant), CHANGELOG.md (Unreleased)

- [x] Avslut och start med HA-fel: inget sparas, felet i klartext, ifyllt värde fungerar sedan (12,5 km).
- [x] Lyckad hämtning, andra vägen lyckas, annan bil: som specen.
- [x] Inte inställt: svensk text.
- [x] Sparat slutvärde används; utvägen via Redigera fungerar.
- [x] Två resor i följd, byte av resa, kortet för pågående resa.
- [x] `12 345` sparas som 12345.
- [x] Nätfel och svar som inte är JSON.
- [x] Hämtning på minst 35 s direkt mot webben lyckas.
- [x] Sidans övriga felbesked (redigera, ta bort, start, avslut) i klartext.
- [x] README och CHANGELOG.

## Acceptansprov (testare)

- Commit 0be8ceb, `.team/issue-19/prov/`. Kör: `.team/issue-19/prov/kor.sh [chromium] [webkit] [langsam]`; enskilda fall med `FALL=namn1,namn2`.
- Rött mot nuvarande webb: 21 fall, 5 gröna, 16 röda, 56 s utan bygge. Gröna redan nu och ska förbli det: `avslut_andra_vagen`, `start_andra_vagen`, `annan_bil`, `utvagen_redigera`, `mall_behaller_startvarde`.
- Går att få grönt: mot en tillfällig lösning (inte sparad) 20 av 21, där det sista var ett fel i provet som är rättat; fallet är sedan grönt för sig.
- Klar: alla 21 gröna. README och CHANGELOG provas inte här.
- Resultat (utvecklare): commit 6065e20, `.team/issue-19/prov/kor.sh` 21 av 21 gröna, 48 s utan bygge. Web-bygget i board.md gick igenom. api är orört.
