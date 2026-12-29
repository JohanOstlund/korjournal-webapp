# 02: Mätarställningar sparas exakt

**What to build:** Km-värden sparas med dubbel precision. Uppgraderingen återställer dolda decimaler från 100 000 km och lämnar allt under oförändrat. Marginalen i avsluta-resa är borta, och den som glömt uppgradera får en varning i loggen. CHANGELOG säger vad som ändras, att uppgraderingen krävs och att sparade sträckor inte räknas om.

**Blocked by:** 01

**Status:** ready-for-agent

Kriteriernas nummer och värdetabellen står i specen.

- [ ] Kriterium 1 och 2: exakt läsning, sträckan 12,2, lägre slut ger 400. Det strikta xfail-testet är ett vanligt, grönt test.
- [ ] Kriterium 3 och 4: hela värdetabellen, i alla fem kolumnerna, från båda utgångslägena, en och två körningar.
- [ ] Kriterium 5: avbruten körning går att köra om.
- [ ] Kriterium 6: pågående resa från före uppgraderingen går att avsluta.
- [ ] Kriterium 7: PostgreSQL och SQLite oförändrade.
- [ ] Kriterium 8: varning mot FLOAT-databas, ingen annars, inget schema ändras vid start.
- [ ] Kommandot säger vilka kolumner det ändrar.
