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

## Acceptanstester

`api/tests/test_migrationer.py` (utgångslägen `fore_001`, `omarkt`, `omarkt_utan_vehicle_reg`). Röda före bygget
(14 röda, 5 gröna): 001 faller på att `users.is_admin` finns, eller på att `users` saknas.

## Manuell checklista (byggd image och dokument)

Körs en gång, på slutlig commit. **Säkerhet:** compose-filerna har `container_name: korjournal-api`, samma som
driften på den här datorn. Använd eget projekt (`-p korjournal-issue17-prov`), egen env-fil och en override
med egna `container_name`, images och portar. Ingen `up`, `stop` eller `down` utan dem.

- [ ] Imagen byggd ur `api/` innehåller `alembic.ini` och `alembic/`.
- [ ] README:s stegordning ordagrant (hämta, säkerhetskopia, stoppa, uppgradera, starta) mot egen MariaDB med
      gamla data: dagens omärkta och före 001. Utskriften visar MariaDB/MySQL och databasen, inget lösenord.
- [ ] Dumpen från README:s kommando läses tillbaka i en tom databas, och uppgraderingen går att köra på den.
- [ ] `compose run` med bara `docker-compose.prod.yml` (SQLite), två gånger.
- [ ] PostgreSQL (`docker-compose.postgres.yml`): tom databas och dagens omärkta, två gånger, värden oförändrade.
- [ ] README säger att en återläst dump saknar de dolda decimalerna. Alembic-README och `/deploy` har samma ordning.
- [ ] `git grep -n 'migrate-ha-vehicle-reg\|make migrate' -- ':!.team' ':!.scratch' ':!CHANGELOG.md' ':!RELEASE_NOTES*'` är tom.
- [ ] Raden om alembic-README i `docs/backlog/issue-23.md` är struken.
