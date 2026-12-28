# 04: Home Assistant-kopplingen mot ett låtsas-HA

**What to build:** lyckat svar, tidsgräns och fel prövas utan riktiga anrop, och fel når användaren som 502 eller 504 i klartext.

**Blocked by:** 01

**Status:** klar

Tillägg utanför repot; facilitatorn ger sökvägen.

- [x] Kriterierna under "Home Assistant".
- [x] Rättat: tidsgräns 504; nätfel, HA-fel och obegripligt värde (även `nan` och 200 utan JSON) 502.
- [x] CHANGELOG har rader för det användaren märker.
- [x] Testmiljön ärver inga `HA_*`-variabler. Force körs utan väntan.
- [x] En tillfällig mutation (t.ex. fordonslåset) ger rött test; noterat här.

Mutation: fordonslåset stängdes tillfälligt av. Rött: `test_annat_fordon_an_det_kopplade_ger_409_utan_anrop_till_ha[poll|force]`. Återställt.

Dokument: README (avsnittet Home Assistant), CHANGELOG (`Unreleased` / `Fixed`).

Förslag till backloggen: https://github.com/JohanOstlund/korjournal-webapp/issues/19
