# Design issue-14: testsvit för API:t

Underlag: `spikes/kor.sh` + `spikes/spike.py` (körd 2026-12-28, 18 s, mot MariaDB 11). Radnummer avser `api/app/main.py` på `8c0b043`, före sprintens ändringar; sök på funktionsnamnet.

## Sömmar

Tre, alla redan publika. Testerna importerar aldrig `app`; därför överlever de uppdelningen i #11.

| Söm | Används till | Vad #11 måste behålla |
|---|---|---|
| **HTTP mot en riktig uvicorn-process** (`python -m uvicorn app.main:app`, samma ingång som `api/Dockerfile`) | resor, behörighet, export, HA | sökvägen `app.main:app` och HTTP-vägarna |
| **HA:s HTTP-gränssnitt**: ett låtsas-HA som riktig HTTP-server, valt per användare med `PUT /settings` (`ha_base_url`) | HA-kopplingen | inget |
| **Kommandot `alembic upgrade head`** i `api/`, plus databasens schema i `information_schema` | migrationer | `alembic.ini` och `env.py` |

### Valet: riktig process eller `TestClient`

| | `TestClient(app)` | uvicorn-process (**vald**) |
|---|---|---|
| Miljövariabler | läses vid import (`db.py:8`, `security.py:6`, rad 45-59): conftest måste sätta dem före första importen | en ren miljö byggs per process |
| Ohanterade fel | kastas in i testet om man inte stänger av det | 500, som klienten ser det |
| Inloggningsgräns 5/min | måste nollställas i interna objekt (`limiter`), som #11 flyttar | varje testklient har egen klientadress, se nedan |
| Flera databaser (migrationer) | modulglobal `engine`: kräver omladdning | en process till |
| Kostnad | ingen start | ca 1 s per process |

Nackdel: täckningsgrad mäts inte. Accepterat, ingen har bett om det. Detta är svaret på testarens Q7: ingen intern nollställning behövs.

## Filer

```
api/requirements-dev.txt     -r requirements.txt, pytest, pypdf (fasta versioner)
api/pytest.ini               testpaths = tests, xfail_strict = true
api/tests/conftest.py        fixturer (nedan)
api/tests/fake_ha.py         låtsas-HA
api/tests/pdftext.py         text ur en PDF (används av export och behörighet)
api/tests/test_resor.py  test_behorighet.py  test_export.py  test_home_assistant.py  test_migrationer.py
api/tests/data/schema_fore_001.sql
scripts/test-api.sh          lokalt: engångs-MariaDB + pytest
```

`api/Dockerfile` kopierar bara `requirements.txt` och `app/`, så inget av detta hamnar i imagen. Nya testberoenden: `pytest` (uppdraget) och `pypdf` (enda sättet att visa att PDF:ens text och summor är rätt; ren Python). `httpx` finns redan.

## Fixturer

- **Databas per körning.** Sviten kräver `TEST_DATABASE_URL` (en server där den får skapa databaser). Den använder aldrig `DATABASE_URL`, som på utvecklarens maskin kan peka på driften. Den skapar `korjournal_test_<slump>` (utf8mb4), kör mot den och tar bort just den. Databasnamnet i URL:en ignoreras. Saknas variabeln: tydligt fel, inte skip, annars blir CI grön utan tester.
- **En API-process per körning** på ledig port på 127.0.0.1. Miljön byggs från grunden: bara `PATH`, `HOME` och `LANG` ärvs. Väntan på `/health` har tidsgräns, och loggen skrivs ut om starten eller ett test faller.
- **Extra process:** `starta_api(extra_env, databas_url)` för test som behöver annan miljö eller egen databas (`ny_databas()`). `logga_in` och `ny_anvandare` tar `mot=` för att peka på den. Delar databas med `api` om ingen annan anges. Används sparsamt: ca 1 s per start. Kommandot `alembic` i ticket 05 ska få lika ren miljö; bryt då ut miljöbygget ur `ApiProcess` i stället för att kopiera det.
- **Isolering: ny användare och nytt regnr per test**, inte tömning. Nästan all data hör till en användare. Användare skapas med `POST /admin/users`. Fordon och användarlistan är gemensamma, så ett test räknar aldrig rader i `/admin/users`; det letar efter sin egen användare.
- **Klient = inloggad `httpx.Client`** med
  - egen `X-Forwarded-For` vid inloggning. uvicorn litar på huvudet från 127.0.0.1, så varje klient får egen räknare i inloggningsgränsen. Åtta inloggningar i rad provade.
  - `max_keepalive_connections=0`. uvicorn stänger anslutningen efter en ohanterad 500, och nästa anrop på samma anslutning får då ibland `ReadError`. Det hände i spiken.
- **Låtsas-HA**: `ThreadingHTTPServer` på port 0, en per test. Testet väljer svar per väg (status, kropp, fördröjning) och läser vilka anrop som kom in, inklusive `Authorization`. Inga mockar av `httpx`.

## Per punkt

1. **Resor.** Bara HTTP. "Omladdning" i #2 = `GET /trips` och sedan `POST /trips/finish` utan `purpose`: syftet står kvar. Fasta datum utan tidszon i testdata. Mätarvärden med högst sex siffror där testet inte gäller FLOAT-felet (P2).
   - Reglerna ligger samlade i `validate_trip`, som create, update och finish anropar. Tidszon räknas om i fälttypen `UtcDateTime`, så resten av koden ser bara naiv UTC.
   - **FLOAT-marginal, bara i finish:** startvärdet läses avrundat ur databasen, så `float_slack` släpper igenom en halv enhet i sjätte siffran (0,5 km vid 123 457; 0,005 km vid 1 000). Skillnaden blir då 0, aldrig negativ. Create och update jämför två värden ur samma anrop och har ingen marginal. Känd kant: ändras en resa med `PUT` med det avrundade startvärdet och ett nytt slutvärde strax under ger det 400; användaren kan rätta startvärdet. `float_slack` ska bort när kolumnen blir DOUBLE.
2. **Behörighet.** Två användare och admin. Byggt i ticket 02:
   - Vägar som kräver inloggad session, inte API-token, använder beroendet `get_session_user`.
   - Radering av användare förlitar sig på databasens `NOT NULL` och främmande nycklar (`IntegrityError` ger 409). En ny tabell som hör till en användare får skyddet bara om dess `user_id` är `NOT NULL`.
   - Testet jämför `/openapi.json` med sina listor: en ny väg måste in i `SKYDDADE` eller `OPPNA`. Klienter utan inloggning fås med fixturen `ny_klient`.
3. **Export.** CSV: avkoda `utf-8-sig`, läs med `csv`, `;` som avgränsare. CSV har ingen summarad; testet summerar kolumnen. PDF: text med `pypdf`, normalisera blanksteg, kontrollera rader, `Månadssumma` och `Totalt`. Å, ä, ö går att läsa ut (provat). Fritext som går in i en `Paragraph` i `pdf.py` ska alltid genom `_text`.
4. **Home Assistant.** Pollens gräns är 10 s och hårdkodad (rad 638): ett enda test tar 10 s. Force körs med `wait_seconds=0` (parametern finns, rad 655). Force-anropets 60 s testas inte. Ingen ny inställning för tidsgränser. Anrop till HA går genom `ha_request`, som gör om alla fel till 502 eller 504. Undantaget är cacheuppdateringen i force, som får misslyckas tyst och därför har kvar sitt eget anrop.
5. **Migrationer.** Se nästa avsnitt.

## Migrationer: vad finns i dag

Två vägar som inte känner till varandra:

- **Driften:** `Base.metadata.create_all()` vid start (rad 104). Skapar tabeller som saknas, lägger aldrig till kolumner. Kolumner läggs till med skript (`scripts/migrate-ha-vehicle-reg.sh`). Ingen `alembic_version`, och alembic-mappen finns inte i imagen.
- **Alembic:** 001 (`users.is_admin`) och 002 (`ha_settings.vehicle_reg`). Ingen grundmigration, så `upgrade head` på en tom databas kan inte fungera. Den fungerar inte alls i dag: `env.py:17-18` importerar `Location` och `Template`, som inte finns, och `Base` från `app.db`, som saknar tabeller (modellernas `Base` ligger i `models.py`).

**"En databas från före `api/alembic/versions`"** = schemat som `create_all` gav vid `c810f40^` (2025-10-12): utan `is_admin`, `vehicle_reg` och hela tabellen `api_tokens` (kom 2025-10-22 utan migration). Det fryses som SQL i `schema_fore_001.sql`, med en användare, en resa med å, ä, ö och en HA-inställning. Det får aldrig skapas ur dagens modeller, för då följer det med dem.

**Testet:**
1. Läs in den frysta filen i en egen databas och kör `alembic upgrade head`.
2. Starta API:t mot den. Det behövs: `api_tokens` skapas bara av `create_all`.
3. Logga in som den gamla användaren över HTTP och läs resan och inställningen.
4. Jämför kolumner (namn, typ, null), index och främmande nycklar i `information_schema` mot databasen som API:t självt skapade från tomt.

Standardvärden jämförs inte: 001 ger `is_admin` `DEFAULT 0`, modellen inget. Ofarligt och den enda skillnaden i kolumner (provat; index och nycklar jämfördes inte i spiken). Jämförelsen mot en nyskapad databas väljs före `compare_metadata`: den behöver inte importera modellerna och är lika sträng oavsett alembics version.

**Rättning som krävs:** två importrader i `env.py`. Provat med rättningen: 001 och 002 går igenom.

**Bevisar inte:** att driftens databas går att uppgradera med alembic. Den har redan kolumnerna, så 001 skulle falla på dubblett. README rad 289 och `make migrate` pekar på alembic i en container där det saknas.

## MariaDB i CI och lokalt

- **CI:** jobbet `api` har redan tjänsten `mariadb:11`. Lägg till `TEST_DATABASE_URL` i jobbets `env`, `requirements-dev.txt` i `pip install` och `cache-dependency-path`, och steget `python -m pytest`. Behåll `ci-smoke.sh` och kör det före. Inget nytt jobb.
- **Lokalt:** `scripts/test-api.sh [pytest-argument]` startar `mariadb:11` med `--rm --memory 1g --tmpfs /var/lib/mysql`, namnet `korjournal-webapp-test-<pid>` (sprinten sätter `NAMN=korjournal-webapp-issue-14-...`), slumpad port bara på loopback (`-p 127.0.0.1::3306`), `docker stop` i `trap` och `timeout` runt pytest. Python väljs med `PYTHON` (förval `python3`); README visar hur man gör en venv.
- **Biblioteket `testcontainers`** valdes bort: nytt beroende, och CI har redan en tjänst. Samma variabel räcker på båda ställena.
- **Tid:** hela spiken tog 18 s varav 10 s är HA-gränsen. Riktmärke för sviten: under 1 minut. bcrypt kostar ca 0,2 s per skapad användare eller inloggning.

## Överlapp med team/issue-13 (PR #16)

| Fil | Hos dem | Hos oss |
|---|---|---|
| `CHANGELOG.md` | nytt `## [Unreleased]` med `Security` och `Notes` | rad under `Fixed` för rättningar: **konflikt**. Den som mergar sist lägger allt under ett `[Unreleased]` |
| `.team/WORKING_AGREEMENT.md` | samma innehåll | ingen konflikt så länge ingen ändrar den |

`web/` rörs inte här. README rörs inte av dem.

## Uppdelning (fem tickets, 1-4 är byggda)

1. Skelett + resor: fixturer, `scripts/test-api.sh`, CI-steg, README. Blockerar resten. Störst: börja med ett enda resetest grönt i CI, sedan resten av punkt 1.
2. Behörighet + rättning av `/auth/tokens`.
3. Export.
4. Home Assistant.
5. Migrationer + rättning av `env.py`.

2-5 är oberoende i sak. Filer som delas: `main.py` rörs av 2 (token, radering), 3 (0 i CSV) och 4 (HA-fel), i skilda funktioner; `CHANGELOG.md` rörs av alla; `conftest.py` av 4 och 5. Bygg dem därför i följd, inte parallellt.

## Gräns för rättningar här

Rättas här: det som annars gör ett kriterium omöjligt (`/auth/tokens`, `env.py`), och lokala ändringar på några rader som PO väljer. **Inte här:** allt som ändrar kolumner. FLOAT till DOUBLE (testarens P2) kräver ALTER mot driften före deploy; det blir eget issue med strikt xfail. `main_old.py` och `routes/auth.py` används inte av appen och rörs inte (hör till #11).

Ingen ADR: besluten rör bara testerna och är lätta att ändra.
