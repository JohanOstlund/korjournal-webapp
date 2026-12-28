# 02: Behörighet och API-token

**What to build:** ingen kommer åt en annans data, adminvägar kräver admin, och API-token går att skapa, använda och ta bort.

**Blocked by:** 01

**Status:** öppen

- [ ] Kriterierna under "Behörighet och API-token".
- [ ] Rättat: skapande av token ger 200; radering av användare med data ger 409.
- [ ] En tillfällig mutation (t.ex. bortplockat ägarfilter) ger rött test; noterat här.
