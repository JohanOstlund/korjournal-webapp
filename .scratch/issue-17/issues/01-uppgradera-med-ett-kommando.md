# 01: En befintlig databas uppgraderas med ett kommando

**What to build:** Den som driftar kör `alembic upgrade head` ur API-imagen, med sina compose-filer, mot vilken befintlig databas som helst: före 001, dagens omärkta, tom eller redan uppgraderad. README, alembic-README och deploy-instruktionen beskriver det i ordningen hämta, säkerhetskopia, stoppa, uppgradera, starta. `make migrate` och HA-skriptet är borta.

**Blocked by:** None (can start immediately)

**Status:** pågår

- [ ] Kommandot lyckas en och två gånger mot schemat före 001 och mot dagens omärkta schema (ny fryst SQL-fil); alla rader finns kvar, km-värdena läses som före och schemat stämmer med en nyskapad databas.
- [ ] Tom databas, PostgreSQL och SQLite: kommandot lyckas.
- [ ] Byggd image: README:s kommandon fungerar ordagrant mot egen MariaDB, inklusive dump och återläsning.
- [ ] Kommandot säger före migrationerna `Databas: <typ> <namn>`, aldrig lösenord, och säger till när databasen är tom (saknar `users`).
- [ ] README och deploy-instruktionen säger att raden ska börja `Databas: mysql` för MariaDB/MySQL (`mariadb` om `DATABASE_URL` börjar så). Står det `sqlite` saknas en `-f`-fil: starta inte API:t, kör om med rätt filer.
- [ ] README säger att en återläst dump saknar de dolda decimalerna. Inga hänvisningar till `make migrate` eller skriptet utanför historiken. Raden om alembic-README i backloggen är struken.
