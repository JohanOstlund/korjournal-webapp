# 04: Home Assistant-kopplingen mot ett låtsas-HA

**What to build:** lyckat svar, tidsgräns och fel prövas utan riktiga anrop, och fel når användaren som 502 eller 504 i klartext.

**Blocked by:** 01

**Status:** öppen

Tillägg utanför repot; facilitatorn ger sökvägen.

- [ ] Kriterierna under "Home Assistant".
- [ ] Rättat: tidsgräns 504; nätfel, HA-fel och obegripligt värde (även `nan` och 200 utan JSON) 502.
- [ ] CHANGELOG har rader för det användaren märker.
- [ ] Testmiljön ärver inga `HA_*`-variabler. Force körs utan väntan.
- [ ] En tillfällig mutation (t.ex. fordonslåset) ger rött test; noterat här.
