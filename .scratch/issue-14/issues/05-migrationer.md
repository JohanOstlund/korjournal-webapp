# 05: En gammal databas går att uppgradera

**What to build:** test som uppgraderar ett fryst schema från före migrationerna och jämför med modellerna.

**Blocked by:** 01

**Status:** klar

- [x] Kriteriet under "Migrationer". Schemat är fryst SQL, inte skapat ur dagens modeller.
- [x] Rättat: `alembic upgrade head` går att köra.
- [x] README:s råd om alembic i containern rättas: kommandot finns inte i imagen, och det passar inte en databas som redan har kolumnerna.
- [x] CHANGELOG har rader under `Unreleased` / `Fixed` för det användaren märker av ändringen.
- [x] En tillfällig mutation (t.ex. borttagen kolumn i 002) ger rött test; noterat här.

Mutation: kolumnen i migration 002 lades tillfälligt inte till. Rött: `test_data_finns_kvar_efter_uppgradering` och `test_uppgraderad_databas_stammer_med_en_nyskapad`. Återställt.

Dokument: README (Felsökning, DB/migration), CHANGELOG (`Unreleased` / `Fixed`).

Förslag till backloggen: https://github.com/JohanOstlund/korjournal-webapp/issues/23
