# 02: Behörighet och API-token

**What to build:** ingen kommer åt en annans data, adminvägar kräver admin, och API-token går att skapa, använda och ta bort.

**Blocked by:** 01

**Status:** öppen

Tillägg utanför repot; facilitatorn ger sökvägen.

- [ ] Kriterierna under "Behörighet och API-token".
- [ ] Rättat: skapande av token ger 200; radering av användare med data ger 409.
- [ ] B kan inte avsluta A:s pågående resa via regnr (404).
- [ ] CHANGELOG har rader för det användaren märker.
- [ ] En tillfällig mutation (t.ex. bortplockat ägarfilter) ger rött test; noterat här.
