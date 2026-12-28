# Sprint issue-14: Bygg en testsvit för API:t

Uppdrag: GitHub-issue #14 (JohanOstlund/korjournal-webapp). Branch: team/issue-14.
Tracker: lokal, `.scratch/issue-14/` (repot saknar `docs/agents/issue-tracker.md`).

## Uppdraget (ur issue #14)

Repot saknar tester. CI kontrollerar att API:t startar, att det går att logga in och att webben bygger, men inte att något räknas eller sparas rätt. Därför kan PR:er inte mergas utan att någon provar för hand.

**Gör:** bygg en testsvit för API:t med pytest, mot det publika HTTP-gränssnittet och inte mot interna funktioner, så att testerna överlever uppdelningen av `main.py` i #11. Det som är viktigast först:

1. **Resor:** starta, avsluta, skapa i efterhand, ändra och ta bort. Mätarställning och sträcka, inklusive ogiltiga värden (slut före start). Syftet ska stå kvar när en resa avslutas efter omladdning (felet i #2).
2. **Behörighet:** en användare kommer inte åt en annans resor, mallar eller inställningar. Adminvägarna kräver admin. API-token fungerar och slutar fungera när den tas bort.
3. **Export:** CSV och PDF för ett år har rätt resor och summor, även med å, ä och ö.
4. **Home Assistant-kopplingen:** lyckat svar, tidsgräns och fel, med ett låtsas-HA. Inga riktiga anrop.
5. **Migrationer:** en databas från före `api/alembic/versions` går att uppgradera, och stämmer med modellerna.

**Klart när**
- `pytest` körs i CI (`.github/workflows/ci.yml`) mot MariaDB, som i drift, och tar högst några minuter.
- Testerna fallerar om beteendet går sönder. Visa det för minst en regel per punkt ovan.
- README säger hur man kör dem lokalt.
- Produktkoden är oförändrad, utom det som krävs för att kunna testa. Fel som testerna hittar blir egna issues, eller rättas här om rättningen är liten.

**Ingår inte:** webbläsartester av webben och uppdelningen av `main.py`.

**Storlek:** en sprint. Ryms inte allt, ta punkterna i ordning.


## Roster

| Roll | Agent-id |
|---|---|
| po | a8d32c21c8a4b899b |
| architect | a033db1808bfd5b5b |
| tester | a6115e80f77b37207 |
| developer | ad2b79de35665955f |

## Verifiering

CI-jobben i `.github/workflows/ci.yml` har inga `paths`-filter: **båda körs på varje PR**, även för dokumentrader. `docker-publish.yml` körs bara på taggar. Repot har ingen lint och ingen typkontroll av Python.

**Jobb `api`** (mapp `api/`, Python 3.12, MariaDB 11). Miljö: `DATABASE_URL`, `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD` enligt ci.yml. `PORT` måste sättas lokalt, 8080 är driftens.
- `pip install -r requirements.txt`
- `PORT=<ledig> ../scripts/ci-smoke.sh` (startar appen, loggar in; bara mot en databas som får slängas)

Nytt från ticket 1, enligt `design.md`:
- CI, i `api/`: `pip install -r requirements-dev.txt && python -m pytest` med `TEST_DATABASE_URL`
- Lokalt, från repots rot: `NAMN=korjournal-webapp-issue-14-test PYTHON=<venv>/bin/python scripts/test-api.sh`

Hela `api`-jobbet lokalt som i CI, från repots rot (kör som skript, `trap` städar):

```bash
P=korjournal-webapp-issue-14
trap 'docker stop $P-api-ci $P-db; docker network rm $P-ci' EXIT
docker network create $P-ci
docker run -d --rm --name $P-db --network $P-ci --memory 1g -e MARIADB_ROOT_PASSWORD=ci -e MARIADB_DATABASE=korjournal mariadb:11
until docker exec $P-db healthcheck.sh --connect --innodb_initialized; do sleep 2; done
U="mysql+pymysql://root:ci@$P-db:3306/korjournal?charset=utf8mb4"
# Före ticket 1: byt requirements-dev.txt mot requirements.txt och ta bort pytest.
timeout 600 docker run --rm --name $P-api-ci --network $P-ci --memory 4g -v "$PWD:/src:ro" \
  -e DATABASE_URL="$U" -e TEST_DATABASE_URL="$U" \
  -e SECRET_KEY=bara-for-ci-0123456789012345678901234567890123456789012345678901234567890 \
  -e ADMIN_USERNAME=admin -e ADMIN_PASSWORD=Bara-for-ci-123 python:3.12 bash -c \
  'cp -r /src/api /src/scripts /tmp/ && cd /tmp/api && pip install -q -r requirements-dev.txt && ../scripts/ci-smoke.sh && python -m pytest'
```

**Jobb `web`** (mapp `web/`, Node 20; värden saknar node, kör i docker): `npm ci && npm run build`

```bash
trap 'docker stop korjournal-webapp-issue-14-web' EXIT
timeout 600 docker run --rm --name korjournal-webapp-issue-14-web --memory 4g -v "$PWD/web:/src:ro" \
  -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api node:20-alpine sh -c \
  'cp -r /src /w && cd /w && rm -rf node_modules .next && npm ci && npm run build'
```

## Andra sprintar i repot

team/issue-13 (PR #16, klar, inte mergad): rör web/ och CHANGELOG.md.

## Läge

- Förberedelse klar, grillning startar.
- Grillning klar (2 rundor): spec och 5 tickets i .scratch/issue-14/. Uppdelningen granskas.
- Ticket 01: acceptanstester röda (bef0028), bygget pågår.
- Ticket 01 klar (96db109). Ticket 02: acceptanstester skrivs.
- Ticket 02 klar (746e88a). Ticket 03 byggd (3965206), granskas och testas.
- Ticket 03-05 klara (HEAD 50cdecf före avslut). origin/main inmergad, CI-jobben gröna lokalt.
- Avslutad 2026-12-28: rapport, förslag #17-#23, PR.

## Körningar

- 2026-12-28, id 09dc8ad4: hela sprinten.
