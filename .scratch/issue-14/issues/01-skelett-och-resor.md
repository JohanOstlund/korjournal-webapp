# 01: Sviten körs i CI och lokalt, och vaktar resorna

**What to build:** `pytest` mot MariaDB i CI och med ett kommando lokalt, med README-avsnitt. Börja med ett enda resetest grönt hela vägen (CI-steg och lokalt kommando), sedan resten av resekriterierna och rättningarna de kräver.

**Blocked by:** None (can start immediately)

**Status:** öppen

- [ ] Kriterierna under "Körning" och "Resor" i specen.
- [ ] Rättat: 400 för sluttid före eller lika med start, slutmätare under start och negativ sträcka i create, update och finish; tidszon räknas om till UTC; ändring utan mätarvärden och sträcka tömmer sträckan.
- [ ] Fixturen kan starta en extra API-process med valda miljövariabler.
- [ ] En resa med start 123456,7 går att avsluta med 123456,7 eller 123456,9.
- [ ] CHANGELOG har rader för det användaren märker.
- [ ] Strikt xfail (`raises=AssertionError`) för avrundad mätarställning (123456,7).
- [ ] En tillfällig mutation i en reseregel ger rött test; noterat här.
- [ ] CI:s befintliga röktest finns kvar.
