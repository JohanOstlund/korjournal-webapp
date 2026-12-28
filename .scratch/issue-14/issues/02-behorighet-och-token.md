# 02: Behörighet och API-token

**What to build:** ingen kommer åt en annans data, adminvägar kräver admin, och API-token går att skapa, använda och ta bort.

**Blocked by:** 01

**Status:** klar

Tillägg utanför repot; facilitatorn ger sökvägen.

- [x] Kriterierna under "Behörighet och API-token".
- [x] Rättat: skapande av token ger 200; radering av användare med data ger 409.
- [x] B kan inte avsluta A:s pågående resa via regnr (404).
- [x] CHANGELOG har rader för det användaren märker.
- [x] En tillfällig mutation (t.ex. bortplockat ägarfilter) ger rött test; noterat här.

Mutation: ägarfiltret i `delete_trip` togs tillfälligt bort. Rött: `test_en_annans_resa_kan_inte_andras_tas_bort_eller_avslutas`. Återställt.

Dokument: README (avsnittet API-token, raden för radering av användare), CHANGELOG (`Unreleased` / `Fixed`).

Förslag till backloggen: https://github.com/JohanOstlund/korjournal-webapp/issues/22
