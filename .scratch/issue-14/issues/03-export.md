# 03: Export av ett år i CSV och PDF

**What to build:** test som visar att årets export har rätt resor och summor, även med å, ä och ö.

**Blocked by:** 01

**Status:** klar

Tillägg utanför repot; facilitatorn ger sökvägen.

- [x] Kriterierna under "Export".
- [x] Rättat: 0 skrivs som `0` i CSV.
- [x] CHANGELOG har rader för det användaren märker.
- [x] Strikt xfail (`raises=AssertionError`) för svensk tid och svenskt år.
- [x] En tillfällig mutation (t.ex. årsgränsen eller summan) ger rött test; noterat här.

Mutation: årets övre gräns i exporten flyttades tillfälligt ett år. Rött: `test_arets_forsta_och_sista_dag_hor_till_aret[csv|pdf]`. Återställt.

Dokument: CHANGELOG (`Unreleased` / `Fixed`). README behövde inget: exportens vägar och parametrar är oförändrade.

Förslag till backloggen: https://github.com/JohanOstlund/korjournal-webapp/issues/18, https://github.com/JohanOstlund/korjournal-webapp/issues/21
