# 02: Mätarställningar sparas exakt

**What to build:** Km-värden sparas med dubbel precision. Uppgraderingen återställer dolda decimaler från 100 000 km och lämnar allt under oförändrat. Marginalen i avsluta-resa är borta, och den som glömt uppgradera får en varning i loggen. CHANGELOG säger vad som ändras, att uppgraderingen krävs och att sparade sträckor inte räknas om.

**Blocked by:** 01

**Status:** klar

Kriteriernas nummer och värdetabellen står i specen.

- [x] Kriterium 1 och 2: exakt läsning, sträckan 12,2, lägre slut ger 400. Det strikta xfail-testet är ett vanligt, grönt test.
- [x] Kriterium 3 och 4: hela värdetabellen, i alla fem kolumnerna, från båda utgångslägena, en och två körningar.
- [x] Kriterium 5: avbruten körning går att köra om.
- [x] Kriterium 6: pågående resa från före uppgraderingen går att avsluta.
- [x] Kriterium 7: PostgreSQL och SQLite oförändrade.
- [x] Kriterium 8: varning mot FLOAT-databas, ingen annars, inget schema ändras vid start.
- [x] Kommandot säger vilka kolumner det ändrar.
- [x] 003 följer 001 och 002: hoppar över tabeller och kolumner som saknas eller redan är rätt, och loggar under `alembic.` så att raderna syns. Tom databas går fortfarande.
- [x] Värden från 100 000 har ett eget test i alla fem kolumnerna (ticket 01:s testdata stannar under gränsen, så de befintliga testerna bevisar inte återställningen).
- [x] Säkerhetskopiorna i README har datum och klockslag i filnamnet, så att en omkörning inte skriver över kopian från före uppgraderingen. Återläsnings- och kontrollkommandona stämmer med namnen.
- [x] Tillagt vid demon: Home Assistants mätarvärde avrundas till en decimal när det hämtas. Given sensorn ger 76543,2109375, when värdet hämtas (poll och force-update-and-poll), then svaret är 76543,2. Inmatade värden avrundas fortfarande inte. CHANGELOG nämner det.

## Acceptanstester

`api/tests/test_migrationer.py` (avsnittet för ticket 02) och `api/tests/test_resor.py` (från 100 000 km).
Före bygget: 22 röda, 59 gröna i de två filerna. Xfail-testet och de två marginaltesterna är ersatta.

## Manuell checklista (det sviten inte visar)

Säkerheten i ticket 01:s checklista gäller: eget projekt, egen env-fil, egna namn och portar.
`ci-smoke.sh` körs aldrig mot port 8080 på den här datorn: ange en ledig `PORT`.

- [ ] Byggd image, README:s block ordagrant mot egen MariaDB med dagens omärkta databas och värden ur
      kriterium 4: `alembic.`-raderna nämner kolumnerna, värdena läses enligt tabellen, ingen varning vid start.
- [ ] Samma image mot en ouppgraderad kopia: API:t startar och varningen syns i `docker compose logs api`.
- [ ] PostgreSQL, tom och omärkt med 123456,78: två körningar, oförändrade värden, ingen varning.
- [ ] README: kopiornas filnamn har datum och klockslag (två körningar i följd ger två filer), och
      återläsnings- och kontrollkommandona använder samma namn.
- [ ] CHANGELOG: vad som ändras, att uppgraderingen krävs, att sparade sträckor inte räknas om.
- [ ] Granskning: varningskontrollen kan inte stoppa starten (`try/except`) och ändrar inget schema.

## Bygget

**Dokument:** `CHANGELOG.md` (Fixed: avrundningen, uppgraderingen och ordningen, sträckor räknas inte om),
`README.md` (datum och klockslag i kopiornas namn, vad steg 4 skriver, felsökningsraden),
`.claude/commands/deploy.md` (sekunder i kopians namn). `api/alembic/README.md`: inget behövdes, den beskriver
redan hur en migration skrivs. Efter granskningen: `README.md` (småsaker) och `CHANGELOG.md` (Home Assistants värde
avrundas till en decimal).

**Körningar 2026-12-29** (arbetsträdet som committades som utvecklarens commit för ticket 02):

- `scripts/test-api.sh`: 219 gröna. `ci-smoke.sh` i containerblocket (eget nät): exit 0. Webbygget: exit 0.
  Sökningen efter `float_slack`, `make migrate` och skriptnamnet: tom.
- Byggd image, egna namn och portar, README:s block utlästa ur filen: MariaDB omärkt med värdetabellen i alla
  fem kolumnerna (läses enligt tabellen före och efter, `alembic.003` nämner kolumnerna, ingen varning, två
  kopior gav två filer); återläst kopia utan uppgradering (varningen i `docker compose logs api`, API:t uppe,
  schemat orört); PostgreSQL tom och omärkt med 123456,78 (två körningar, oförändrat, ingen varning).
  Avvikelser från ordagrant: platshållarna byttes, `docker-compose.yml` utan prod-filen (`build` i stället för
  `pull`), klientcontainern nådde testservern på containeradressen. `/deploy` kördes inte.
- Efter kriterium 11 (9553ee1), testarens körning: 223 gröna, `ci-smoke.sh` exit 0, webbygget exit 0. Ny
  granskare utan fynd på båda Home Assistant-vägarna.
