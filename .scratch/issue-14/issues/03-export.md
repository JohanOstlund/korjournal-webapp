# 03: Export av ett år i CSV och PDF

**What to build:** test som visar att årets export har rätt resor och summor, även med å, ä och ö.

**Blocked by:** 01

**Status:** öppen

Tillägg utanför repot; facilitatorn ger sökvägen.

- [ ] Kriterierna under "Export".
- [ ] Rättat: 0 skrivs som `0` i CSV.
- [ ] CHANGELOG har rader för det användaren märker.
- [ ] Strikt xfail (`raises=AssertionError`) för svensk tid och svenskt år.
- [ ] En tillfällig mutation (t.ex. årsgränsen eller summan) ger rött test; noterat här.
