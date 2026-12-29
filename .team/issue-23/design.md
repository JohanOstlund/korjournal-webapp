# Design issue-23

README rättas mot koden, ett test i API-sviten håller exemplen körbara, och döda filer tas bort. API:t ändras inte.
Allt märkt **kört** är provat 2026-12-29 mot en tillfällig API-process och MariaDB (`scripts/test-api.sh`). Resten är läst i koden.

## 1. Inventering av README.md

### Fel: anropet eller åtgärden fungerar inte
| Rad | Står | Stämmer inte för att | Rättas till |
|---|---|---|---|
| 231-232 | `GET`/`PUT /integrations/home-assistant/settings` | `404`, **kört**. Vägen är `/settings` (`main.py:635,649`) | `/settings` |
| 192 | `?limit=&offset=&year=&month=` | Ignoreras tyst, **kört**. Parametrarna är `vehicle` och `include_active` (`main.py:994`) | de två, plus "högst de 500 senaste" |
| 161 | svar med `token_type`, `expires_in` | Svaret är `{"ok", "user": {"username"}, "access_token"}`, **kört** (`main.py:506-518`) | verkligt svar |
| 149, 155 | `$BASE`, `$CT` | Definieras först på rad 177-183 (`BASE` bara i ett citat) | flytta variabelblocket före första exemplet, `BASE` med |
| 229-230, 273-277 | `poll` och `force-update-and-poll` utan kropp | `422`, **kört**. JSON-kropp krävs, minst `{}` (`HAPollIn`) | nämn kroppen, lägg `payload: "{}"` och `Content-Type` i `kj_force_update` |
| 274, 277, 280, 283 | `"!secret korjournal_base/..."`, `"Bearer !secret ..."` | `!secret` är en YAML-tagg för ett helt värde. Inom citattecken blir den vanlig text, **kört** med YAML-tolk | hela URL:er och hela `Bearer <token>` i `secrets.yaml`, `url: !secret ...` |
| 273 | `kj_force_update` utan `timeout` | HA:s `rest_command` avbryter efter 10 s (HA:s källkod). API:t väntar 35 s och får ta upp till 165 s (`main.py:711-744`) | `timeout: 180` |
| 285-298 | `date`, `startTime`, `carReg`, `type` med flera | `422`, **kört**. Fälten är `TripIn` (`main.py:372`) | se nedan |
| 105 | "Redigera `PEOPLE` överst i skriptet" | Läses ur `ACCESS_PEOPLE` i `.env` (`deploy-access.sh:40,56`) | `ACCESS_PEOPLE` |
| 331 | "`CORS_ORIGINS` i `.env`" | Compose bygger värdet själv och läser inte variabeln, **kört** med `docker compose config` | en annan webbsidas origin läggs till i `CORS_ORIGINS` i `docker-compose.yml` (och i `docker-compose.prod.yml` om den används, den har en egen rad som gäller före). Inte `PUBLIC_ORIGIN`: det är appens egen adress och styr nginx-vhosten (`deploy-access.sh:38,46`) |

### Missvisande
| Rad | Rättas till |
|---|---|
| 5-7 | Senaste taggen är v2.3.2, inte v2.1.0. Ersätt listan med en länk till `CHANGELOG.md`, så att den inte åldras igen |
| 139 | 30 dagar gäller med `.env.example`; utan variabeln är det 24 timmar (`main.py:58`, compose) |
| 71 | SQLite: `docker-compose.yml` har ingen namngiven volym för API:t, så journalen följer inte med efter `docker compose down`. En mening |
| 334 | `migrate-ha-vehicle-reg.sh` använder `SHOW COLUMNS` och fungerar bara på MariaDB. Skriv det |
| 337 | `HA_TOKEN` eller användarens egen token. Raden ligger intill PR #28:s ändring, se Ordning |
| 338 | "PDF kräver year" är fel, men **tas bort av PR #28**. Rör den inte |

Kontrollerat och rätt: övriga vägar i tabellerna, `/auth/tokens`-stycket (**kört**), statuskoderna, exporterna (**kört**, även `vehicle`), PostgreSQL-kommandot (config **kört**), SQLite-start (**kört** utan compose), testavsnittet, `deploy-access.sh --rotate`, versionerna 16/19.

### Nytt HA-exempel
Svarade `200` mot API:t med API-token, även med citattecken i adressen, **kört**. `tojson` i stället för `"{{ x }}"`, annars bryter ett citattecken JSON.

```
"vehicle_reg": {{ car_reg | tojson }}, "started_at": "{{ now().isoformat() }}",
"ended_at": "{{ (now() + timedelta(hours=1)).isoformat() }}",
"start_address": {{ start_addr | tojson }}, "end_address": {{ end_addr | tojson }},
"start_odometer_km": {{ start_odo }}, "end_odometer_km": {{ end_odo }},
"business": true, "purpose": {{ purpose | tojson }}, "driver_name": {{ driver | tojson }}
```

## 2. Andra filer
| Fil | Läge | Rekommendation |
|---|---|---|
| `IMPROVEMENTS.md` | Beskriver en gren från oktober 2025. Fel nu: tester och CI "ej gjorda", admin-lösenord "måste sättas", 30 → 24 timmar, alembic via containern, radnummer, `docker-compose exec db` | **Ta bort.** Inget i repot länkar dit (bara teamets egna filer nämner den). Historiken finns i git och CHANGELOG, uppdelningen av `main.py` i #11 |
| `scripts/populate_trips.sh` | Båda anropen `422`, ändå "Seeded example trips." och slutkod 0, **kört**. Port 8000 | **Ta bort.** Inget pekar på det. Rättat till 8080 skulle det skriva påhittade resor i en riktig journal |
| `Makefile` | `BASE` har port 8000; `ha-force` saknar kropp (`422`); `seed-admin` kör ett skript som inte finns | **Orörd** (PO, `dialog.md` runda 2): issuet och README handlar inte om den. Felen blir en rad i backloggen |
| `postman/` | Fel port, fel fält i Create och Finish, `limit`/`offset`, Force utan kropp | **Ta bort** (PO): `/docs` och `/openapi.json` visar alltid rätt |
| `scripts/delete_all_trips.sh` | Port 8000, högst 500 resor per körning, säger "Deleted" även när anropen nekas | **Utanför**, rad i backloggen. Byt inte porten: förvalet skulle då radera driftens journal |
| `api/alembic/README.md` | Säger att alembic körs i containern, där migrationerna inte finns | **Utanför**, hör ihop med `make migrate` |

## 3. Sömmar
**En söm: HTTP mot den riktiga API-processen**, samma som resten av sviten (`api/tests/conftest.py`). Ny fil `api/tests/test_readme.py` som läser `README.md`, så exemplen provas som de står:

1. **Vägar och parametrar:** varje tabellrad och varje `` `METOD /väg` `` i löptext finns i `GET /openapi.json`, med sina frågeparametrar. Parameternamn i vägen (`{id}`/`{trip_id}`) jämförs inte.
2. **curl-exemplen:** körs med bash efter README:s eget variabelblock. Bara adress, lösenord och token byts.
3. **Svarsexemplet:** samma nycklar som det riktiga svaret från `/auth/token`.
4. **HA-exemplen:** YAML läses med `!secret` ur README:s `secrets.yaml`, mallen renderas med Jinja och skickas med en API-token. `kj_create_trip` ska ge `200` och rätt sparade värden. `kj_force_update` går mot `latsas_ha` med `wait_seconds=0`; `timeout` ska vara minst 165.

Testet ska också falla om det inte hittar några rader eller block, annars blir en omskriven rubrik tyst grön.

- **Nytt testberoende:** `jinja2` (låst) i `requirements-dev.txt`, samma mallspråk som HA. `PyYAML` skrivs ut där, i dag kommer det bara via uvicorn. Inget nytt i imagen.
- **Valt bort:** `app.openapi()`/`TestClient`. Sviten importerar aldrig `app`, så att den överlever #11.
- **Valt bort:** permanent test av compose och `.env`. Rad 105 och 331 kontrolleras en gång för hand.

## 4. Backlog och andra sprintar
- `docs/backlog/issue-15.md`: inget fynd rör README, skripten eller API-testerna. Alla rader ligger kvar.
- `docs/backlog/issue-18.md` (i PR #28): `list_trips` tar bara de 500 senaste. Koden ändras inte här, README nämner gränsen.
- **Issue-18 är klar men inte mergad (PR #28).** Den ändrar README (efter exporttabellen och rad 338), CHANGELOG och `conftest.py`. #13-#15 är mergade.

**Ordning:** rör inte exporttabellen, rad 337-338 eller `conftest.py` så länge #28 är öppen. Rad 337 tas om #28 hunnit mergas, annars blir den kvar. CHANGELOG kan krocka på en rad, enkel att lösa.

## 5. Verifiering
Inga `paths`-filter i `ci.yml`, så båda jobben gäller. `docker-publish.yml` körs inte på en PR.

- **api**, i `api/`: `pip install -r requirements-dev.txt`, `../scripts/ci-smoke.sh`, `python -m pytest` (env enligt `ci.yml`)
- Lokalt, från roten: `NAMN=korjournal-issue23-test PYTHON=<venv>/bin/python scripts/test-api.sh`, under arbetet med `tests/test_readme.py`
- **web**, från roten: `docker run --rm --memory 4g --name korjournal-issue23-web -v "$PWD/web:/src:ro" -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api node:20-alpine sh -c 'cp -r /src /app && cd /app && npm ci && npm run build'`
- Kvarvarande hänvisningar: `git grep -n 'IMPROVEMENTS\|populate_trips\|postman' -- ':!.team' ':!.scratch' ':!CHANGELOG.md'` ska vara tom

## 6. Storlek
Ryms i en sprint. **En ticket:** testet rött, README rättad, filerna borttagna och CHANGELOG. Delas den hamnar testet och README i olika tickets, och då är ingen av dem klar för sig. Ingen ADR: inget beslut är svårt att ändra.
