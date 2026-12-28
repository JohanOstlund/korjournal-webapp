# 05: En gammal databas går att uppgradera

**What to build:** test som uppgraderar ett fryst schema från före migrationerna och jämför med modellerna, plus den samlade CHANGELOG-raden.

**Blocked by:** 01, 02, 03, 04 (CHANGELOG samlas här)

**Status:** öppen

- [ ] Kriteriet under "Migrationer". Schemat är fryst SQL, inte skapat ur dagens modeller.
- [ ] Rättat: `alembic upgrade head` går att köra.
- [ ] README:s råd om alembic i containern rättas: kommandot finns inte i imagen, och det passar inte en databas som redan har kolumnerna.
- [ ] CHANGELOG har rader under `Unreleased` / `Fixed` för det användaren märker av 01-05.
- [ ] En tillfällig mutation (t.ex. borttagen kolumn i 002) ger rött test; noterat här.
