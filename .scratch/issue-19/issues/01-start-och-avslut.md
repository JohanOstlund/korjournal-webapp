# 01: Start och avslut sparar inget utan mätarställning i tysthet

**What to build:** Start och avslut stoppar och ber om värdet när det varken är ifyllt eller går att hämta, fälten hör till en resa, och hämtningen hinner bli klar. Se specens Acceptanskriterier. Bygg avslut med HA-fel först.

**Blocked by:** None (can start immediately)

**Status:** öppen

- [ ] Avslut och start med HA-fel: inget sparas, felet i klartext, ifyllt värde fungerar sedan (12,5 km).
- [ ] Lyckad hämtning, andra vägen lyckas, annan bil: som specen.
- [ ] Inte inställt: svensk text.
- [ ] Sparat slutvärde används; utvägen via Redigera fungerar.
- [ ] Två resor i följd, byte av resa, kortet för pågående resa.
- [ ] `12 345` sparas som 12345.
- [ ] Nätfel och svar som inte är JSON.
- [ ] Hämtning på minst 35 s direkt mot webben lyckas.
- [ ] Sidans övriga felbesked (redigera, ta bort, start, avslut) i klartext.
- [ ] README och CHANGELOG.

## Acceptansprov (testare)

- Commit 0be8ceb, `.team/issue-19/prov/`. Kör: `.team/issue-19/prov/kor.sh [chromium] [webkit] [langsam]`; enskilda fall med `FALL=namn1,namn2`.
- Rött mot nuvarande webb: 21 fall, 5 gröna, 16 röda, 56 s utan bygge. Gröna redan nu och ska förbli det: `avslut_andra_vagen`, `start_andra_vagen`, `annan_bil`, `utvagen_redigera`, `mall_behaller_startvarde`.
- Går att få grönt: mot en tillfällig lösning (inte sparad) 20 av 21, där det sista var ett fel i provet som är rättat; fallet är sedan grönt för sig.
- Klar: alla 21 gröna. README och CHANGELOG provas inte här.
