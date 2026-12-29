# 01: Exporten följer resdatum i svensk tid

**What to build:** CSV och PDF väljer, daterar och summerar resor efter resdatum i svensk tid, och PDF utan år ger innevarande svenska år. Se specens Acceptanskriterier.

**Blocked by:** None (can start immediately)

**Status:** pågår

- [ ] Nyår: 2025-01-01 00:30 finns i 2025 (datum och År rätt), inte i 2024.
- [ ] Nyårsafton: 2024-12-31 23:30 finns i 2024, inte i 2025.
- [ ] Sommartid: 2025-07-01 00:30 får 2025-07-01, 2025-06-30 23:30 får 2025-06-30.
- [ ] Resan 1 juli 00:30 (7 km) står i månadssumman för 2025-07, inte 2025-06.
- [ ] CSV utan år ger alla år med svenska datum och År.
- [ ] PDF utan år räknar året i svensk tid vid varje anrop.
- [ ] `year=1` ger som före: CSV 200 med bara rubriker, PDF 404.
- [ ] Xfail-märket för svensk tid borta och testet grönt. Xfail för avrundade mätarställningar (#17) står kvar.
- [ ] Byggd API-image har tidszonsdata.
- [ ] README (exportavsnittet, raden "PDF kräver year") och CHANGELOG (`Fixed` och `Notes`) uppdaterade. `Notes` säger också att sidan Milersättning fortfarande räknar i UTC.
