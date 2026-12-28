# 01: Sviten körs i CI och lokalt, och vaktar resorna

**What to build:** `pytest` mot MariaDB i CI och med ett kommando lokalt, med README-avsnitt. Börja med ett enda resetest grönt hela vägen (CI-steg och lokalt kommando), sedan resten av resekriterierna och rättningarna de kräver.

**Blocked by:** None (can start immediately)

**Status:** klar

- [x] Kriterierna under "Körning" och "Resor" i specen.
- [x] Rättat: 400 för sluttid före eller lika med start, slutmätare under start och negativ sträcka i create, update och finish; tidszon räknas om till UTC; ändring utan mätarvärden och sträcka tömmer sträckan.
- [x] Fixturen kan starta en extra API-process med valda miljövariabler.
- [x] En resa med start 123456,7 går att avsluta med 123456,7 eller 123456,9.
- [x] CHANGELOG har rader för det användaren märker.
- [x] Strikt xfail (`raises=AssertionError`) för avrundad mätarställning (123456,7).
- [x] En tillfällig mutation i en reseregel ger rött test; noterat här.
- [x] CI:s befintliga röktest finns kvar.

Mutation: villkoret för slutmätare under start i `validate_trip` sattes tillfälligt till falskt. Rött (4 fall): `test_slutmatare_under_start_avvisas_med_besked_pa_svenska[create|update|finish]` och `test_resan_kan_avslutas_med_ratt_varde_efter_ett_avvisat`. Återställt.

Dokument: README (avsnittet Tester, reglerna under Resor), CHANGELOG (`Unreleased` / `Fixed`).

Förslag till backloggen: https://github.com/JohanOstlund/korjournal-webapp/issues/17, https://github.com/JohanOstlund/korjournal-webapp/issues/20
