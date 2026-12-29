Kan mergas utan granskning: nej, uppgraderingen skriver om sparade värden och kräver säkerhetskopia och ett manuellt steg.

# Sprint issue-17: mätarställningar sparas exakt

## Antaganden att verifiera
1. **Går inte att ångra:** under 100 000 km blir det visade värdet det sparade. En inmatad andra decimal försvinner (12345,67 förblir 12345,7).
2. Ingen mätare ger mer än en decimal. Från 100 000 km återställs en (123457 blir 123456,7).
3. Sparade sträckor räknas inte om, så en gammal resa kan ha en sträcka som inte är skillnaden mellan mätarställningarna.
4. Ett kort stopp av API:t går bra.
5. En varning i loggen räcker mot glömd uppgradering; API:t vägrar inte starta, men värden avrundas då och en resa kan nekas vid avslut.
6. Inget km-värde överstiger 1 000 000.

## Byggt
- **01, klar:** en befintlig databas uppgraderas med `alembic upgrade head` ur API-imagen. `make migrate` och `scripts/migrate-ha-vehicle-reg.sh` är borttagna.
- **02, klar:** km-kolumnerna är `DOUBLE`, migration 003 behåller värdena och återställer dolda decimaler, avrundningsmarginalen är borta. Home Assistants värde avrundas till en decimal (annars hade långa decimaler börjat synas).

Issuet hade fel på två punkter: ett rakt typbyte förvanskar värden, och avrundade värden går oftast att återskapa. #20 och #21 togs inte med (annan del av koden, för mycket för en PR).

## Dyrt att ändra
Alembic ur API-imagen är nu enda uppgraderingsvägen, och varje ny migration måste tåla en databas som redan har ändringen ([ADR 0001](../../docs/adr/0001-schemat-uppgraderas-med-alembic-ur-api-imagen.md)).

## Öppna risker
- **Inte provat mot din MariaDB-version eller en kopia av driftens data** (provat på 10.3–11 och MySQL 8.0). Säkerhetskopiera, och jämför en CSV-export före och efter: under 100 000 km ska den vara identisk.
- `/deploy` har inte körts i sin helhet.
- En återläst MariaDB-dump saknar de dolda decimalerna.

## Hände under sprinten
Testarens första röktest gick mot port 8080, alltså din körjournal i drift: `GET /health`, `GET /auth/me` och ett **nekat inloggningsförsök som `admin`** med CI-lösenordet, cirka kl. 10:27 den 29/12. Inga data ändrades.

## Verifiering (9553ee1)
223 tester gröna, `ci-smoke.sh` exit 0, webbygget exit 0. Uppgraderingen provad mot byggd image (MariaDB, SQLite, PostgreSQL).

## Dokument
README, `api/alembic/README.md`, `.claude/commands/deploy.md` och `release.md`, CHANGELOG, ADR 0001, `docs/backlog/`.

## Förslag att granska
Inga nya issues.

## Nytt i backloggen
4 rader i [`docs/backlog/issue-17.md`](../../docs/backlog/issue-17.md) (en `medel`: SQLite utan namngiven volym). Borttagen: raden om alembic-README i `issue-23.md`.

## Så justerar du
Ändra `.scratch/issue-17/` eller filerna i `.team/issue-17/`, eller skriv i `feedback.md`, och kör `/ai-team:sprint issue-17`.

## Release

- Mätarställningar från 100 000 km sparas nu exakt: 123456,7 visas inte längre som 123457, och sträckan blir rätt.
- Vid uppgraderingen kommer dolda decimaler från 100 000 km tillbaka. Värden under 100 000 km visas som förut.
- Redan sparade sträckor räknas inte om, så en gammal resa kan visa mätarställningar vars skillnad inte är sträckan.
- En resa kan inte längre avslutas med en mätarställning som är lägre än startvärdet, inte ens strax under.
- Mätarställningen från Home Assistant avrundas till en decimal.
- Databasen måste uppgraderas innan den nya versionen startas. Kör stegen nedan i ordning, med samma `-f`-filer som du startar med.

Hämta den nya versionen:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml pull
```

Säkerhetskopiera. Så här för MariaDB på en annan dator, med värdena i `NAS_DB_*`; för PostgreSQL och SQLite, se README under Uppgradera. En återläst MariaDB-dump saknar de dolda decimalerna.

```bash
read -rsp 'Databaslösenord: ' MYSQL_PWD && export MYSQL_PWD && echo
(umask 077; docker run --rm -e MYSQL_PWD mariadb:11 mariadb-dump -h <NAS_DB_HOST> -P <NAS_DB_PORT> -u <NAS_DB_USER> --single-transaction <NAS_DB_NAME> > ~/korjournal-fore-$(date +%F-%H%M%S).sql)
ls -l ~/korjournal-fore-*
```

Stoppa API:t och uppgradera:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml stop api
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm --no-deps api alembic upgrade head
```

Kontrollera raden `Databas:` i utskriften. Har du MariaDB eller MySQL och det står `sqlite` saknas en `-f`-fil: starta inte, kör om med rätt filer. Kör du SQLite med bara `docker-compose.yml` gäller ett eget kommando, se README under Uppgradera.

Starta:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```
