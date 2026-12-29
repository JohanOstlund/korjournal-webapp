# Korjournal Webapp

En fullständig körjournal med **fleranvändarsupport**, **resmallar**, **milersättningsberäkning** och **Home Assistant-integration**.

Vad som är nytt i varje version står i [CHANGELOG.md](CHANGELOG.md).

---

## Funktionalitet

- **Fleranvändarsupport** med admin-roll och användarhantering.
- Skapa resor med start-/sluttid, adresser, mätarställning och automatisk distansberäkning.
- Starta och avsluta resor i två steg (`/trips/start` + `/trips/finish`).
- Typer: **Tjänst** eller **Privat**, med syfte, förare och registreringsnummer.
- **Resmallar** – spara och återanvänd vanliga resor.
- **Milersättning/reseavdrag** – beräkna avdrag enligt Skatteverkets regler (egen bil, förmånsbil el/fossil).
- Exportera **PDF** och **CSV** per år med månadssummor och totalsumma.
- **Home Assistant-integration** med force-update av mätarställning (konfigurerbart per användare,
  och låsbar till ett enskilt regnr).
- **Installerbar som app** på iPhone och Android (PWA), nåbar utifrån bakom en registreringslänk.
- **Personal Access Tokens (PAT)** för API-åtkomst från automationer.
- Rate limiting, structured logging och bcrypt-hashade lösenord.

---

## Arkitektur

| Komponent | Teknologi |
|-----------|-----------|
| **API** | FastAPI (Python 3.12) |
| **Frontend** | Next.js 16 + React 19 |
| **Databas** | MariaDB, PostgreSQL eller SQLite |
| **Distribuering** | Docker Compose |

---

## Installation (Docker)

### 1. Klona

```bash
git clone https://github.com/JohanOstlund/korjournal-webapp.git
cd korjournal-webapp
```

### 2. Skapa `.env`

```bash
cp .env.example .env
# Redigera .env med dina värden
```

Se `.env.example` för dokumentation av alla variabler.

### 3. Välj databas och starta

Det finns tre alternativ:

**Extern MariaDB** (t.ex. NAS) – fyll i `NAS_DB_*`-variablerna i `.env`:
```bash
docker compose up -d
```

**PostgreSQL i Docker** – fyll i `DB_USER`/`DB_PASS` i `.env`:
```bash
docker compose -f docker-compose.yml -f docker-compose.postgres.yml up -d
```

**SQLite** (enklast, bra för test) – kommentera bort `DATABASE_URL` i `docker-compose.yml`:
```bash
docker compose up -d
```
Journalen har då ingen namngiven volym: efter `docker compose down` startar API:t med en tom databas.

### 4. Öppna webben

```
http://<SERVER_HOST>:3001
```

Admin-användare skapas automatiskt vid första start utifrån `ADMIN_USERNAME` / `ADMIN_PASSWORD` i `.env`.

---

## Uppgradera

API:t skapar saknade tabeller vid start men ändrar aldrig befintliga. Uppgradera därför databasen
med varje ny version, **innan** den nya versionen startas. Kommandot går att köra på varje
databas, även en som redan är uppgraderad, och går att köra om efter ett avbrott.

Kommandona nedan gäller `-f docker-compose.yml -f docker-compose.prod.yml`. Byt till **samma
`-f`-filer som du startar med**, i alla stegen.

**1. Hämta den nya versionen.**

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml pull
```

Bygger du själv från ett utcheckat repo (utan `docker-compose.prod.yml`): `git pull` och sedan
`docker compose -f docker-compose.yml build`, med dina `-f`-filer.

**2. Säkerhetskopiera databasen.**

Kopian innehåller lösenordshashar och HA-token. Lägg den utanför repot; kommandona nedan lägger
den i din hemkatalog, läsbar bara för dig, med datum och klockslag i namnet så att en ny kopia
inte skriver över den från före uppgraderingen.

MariaDB på en annan dator (värdena i `NAS_DB_*`). Lösenordet frågas efter och hamnar inte i
skalets historik:

```bash
read -rsp 'Databaslösenord: ' MYSQL_PWD && export MYSQL_PWD && echo
(umask 077; docker run --rm -e MYSQL_PWD mariadb:11 mariadb-dump -h <NAS_DB_HOST> -P <NAS_DB_PORT> -u <NAS_DB_USER> --single-transaction <NAS_DB_NAME> > ~/korjournal-fore-$(date +%F-%H%M%S).sql)
```

PostgreSQL i Docker:

```bash
(umask 077; docker compose -f docker-compose.yml -f docker-compose.postgres.yml exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > ~/korjournal-fore-$(date +%F-%H%M%S).sql)
```

SQLite (kör efter steg 3, när API:t står stilla), med bara `docker-compose.prod.yml`:

```bash
f=~/korjournal-fore-$(date +%F-%H%M%S).db
docker compose -f docker-compose.prod.yml cp api:/app/data/app.db "$f" && chmod 600 "$f"
```

SQLite med bara `docker-compose.yml`:

```bash
f=~/korjournal-fore-$(date +%F-%H%M%S).db
docker compose -f docker-compose.yml cp api:/app/data/app.db "$f" && chmod 600 "$f"
```

Kontrollera direkt efter kopieringen att filen finns och inte är tom (`ls -l ~/korjournal-fore-*`).

En dump från MariaDB eller MySQL skriver mätarställningarna med sex siffror. En **återläst dump
saknar därför de decimaler** som databasen har sparat men inte visar (123456,7 blir 123457). Den
ger tillbaka journalen så som den visades före uppgraderingen.

MariaDB-dumpen ska läsas tillbaka i en **tom** databas, till exempel en nyskapad. Läses den in
över en uppgraderad databas ligger versionsmärkningen kvar, och nästa uppgradering hoppar då över
allt.

```bash
docker run --rm -i -e MYSQL_PWD mariadb:11 mariadb -h <NAS_DB_HOST> -P <NAS_DB_PORT> -u <NAS_DB_USER> <TOM_DATABAS> < ~/korjournal-fore-<DATUM-KLOCKSLAG>.sql
```

**3. Stoppa API:t.**

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml stop api
```

**4. Uppgradera.**

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm --no-deps api alembic upgrade head
```

Kontrollera raden `Databas:` i utskriften innan du går vidare. Har du MariaDB eller MySQL ska det
stå `Databas: mysql` och databasens namn (`Databas: mariadb` om din `DATABASE_URL` börjar med
`mariadb`), och med PostgreSQL `Databas: postgresql`. Står det `Databas: sqlite` fast du inte
använder SQLite saknas en `-f`-fil: **starta inte API:t**, kör om kommandot med rätt filer.

**5. Starta.**

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

Kontrollera några resor efteråt. Har du MariaDB eller MySQL sedan tidigare skriver steg 4 vilka
km-kolumner det ändrar; decimaler som varit dolda från 100 000 km syns sedan igen. Den förra
versionen av API:t fungerar mot en uppgraderad databas, så det går att backa utan att läsa
tillbaka säkerhetskopian.

**Undantag: SQLite med bara `docker-compose.yml`.** Databasen ligger då i en volym utan namn, och
`run` i steg 4 får en egen, tom databas. Ta inte bort containern efter steg 3 (inget `down`), och
kör det här i stället för kommandot i steg 4. Det uppgraderar den stoppade containerns databas:

```bash
docker run --rm --volumes-from "$(docker compose -f docker-compose.yml ps -aq api)" "$(docker compose -f docker-compose.yml config --images api)" alembic upgrade head
```

Utskriften ska visa `Databas: sqlite /app/data/app.db` och inte säga att databasen är tom. Fortsätt
sedan med steg 5.

---

## Åtkomst utifrån

Appen anropar API:t på `/api` på samma origin som webben. Det gör att den
fungerar likadant hemma (`http://<SERVER_HOST>:3001`) som utifrån
(`https://<din-domän>`), utan CORS och utan mixed content. Sätt `PUBLIC_ORIGIN`
i `.env` till adressen appen nås på utifrån.

Att lägga appen öppet på internet är inte önskvärt, så åtkomsten går genom en
grind i nginx: en **engångsregistrerad cookie per person**. Du öppnar din länk
en gång på telefonen och är därefter inne för gott; enheter på LAN släpps förbi
utan cookie, och alla andra får 404 — en portscanner ska inte ens se att det
finns något här.

```bash
sudo -v                          # grinden skriver i /etc/nginx
scripts/deploy-access.sh         # skriver vhost, laddar om, verifierar, skriver ut länkarna
scripts/deploy-access.sh --rotate  # nya hemligheter, av-registrerar alla enheter
```

Lägg till någon i `ACCESS_PEOPLE` i `.env` och kör skriptet igen. Vid omkörning
återanvänds befintliga hemligheter, så ingen kastas ut i onödan.

Grinden ersätter **inte** inloggningen — appens egen auth (bcrypt, JWT, rate
limit på 5 försök/minut) gäller fortfarande. Den är ett lager utanpå.

Två saker att kontrollera:

- **Port 3001 och 8080 får inte vara port-forwardade i routern** parallellt med
  443, annars går hela grinden att gå runt.
- **LAN-undantaget bygger på att externa anrop har publika käll-IP:n.** En router
  som source-NAT:ar port forwards får hela internet att se ut som LAN. Skriptet
  tittar i `access.log` och varnar om det inte kan bekräfta motsatsen.

---

## PWA (hemskärmsapp)

Appen är installerbar på iPhone och Android från https-adressen — manifest,
ikoner, service worker och offline-sida ingår.

- **iPhone:** Safari → Dela → *Lägg till på hemskärmen*.
- **Android:** Chrome → menyn → *Installera app*.

Webben kräver minst Safari/iOS 16.4 eller Chrome, Edge eller Firefox 111.

Service workern kräver secure context och registreras därför aldrig över LAN:ets
http. Appen fungerar ändå där, men installera från https-adressen.

Ingenting som kommer från servern cachas som svar på en navigering: sidorna är
inloggningsskyddade och resorna ändras hela tiden, så en cachad sida skulle
kunna visa ett skal som tror att du fortfarande är inloggad. Bara hashade
byggartefakter och ikoner ligger i cachen.

Sessionen lever `ACCESS_TOKEN_EXPIRE_MINUTES` (30 dagar med `.env.example`,
24 timmar om variabeln saknas) och överlever att appen stängs. Det finns ingen spärrlista för utfärdade tokens —
byt `SECRET_KEY` för att ogiltigförklara allihop på en gång.

---

## Autentisering

Exemplen med `curl` använder de här variablerna. `BASE` är API:ts adress (port 8080 som standard).

```bash
BASE="http://localhost:8080"
TOKEN="<DIN_TOKEN>"
AUTH="Authorization: Bearer $TOKEN"
CT="Content-Type: application/json"
```

### Logga in (cookie-baserat, används av webben)
```bash
curl -sX POST "$BASE/auth/login" -H "$CT" \
  -d '{"username":"admin","password":"ditt_lösenord"}'
```

### Hämta token (JWT, för API-anrop)
```bash
curl -sX POST "$BASE/auth/token" -H "$CT" \
  -d '{"username":"admin","password":"ditt_lösenord"}'
```

**Svar:**
```json
{"ok":true,"user":{"username":"admin"},"access_token":"<JWT>"}
```

**Skyddade anrop:** `Authorization: Bearer <token>`

### API-token (för automationer)

Skapas med `POST /auth/tokens` (`{"name": "...", "expires_days": 90}`, utan `expires_days`
går den aldrig ut; annars minst 1). Klartexten lämnas bara en gång, i svarshuvudet `X-Plain-API-Token`, och
används sedan som `Bearer`. `GET /auth/tokens` listar och `DELETE /auth/tokens/{id}` återkallar.
Att skapa och återkalla kräver inloggning; en API-token får `403`.
`expires_days` får vara högst 36500, `name` och `scope` högst 100 tecken, annars `422`.

### Användarnamn och lösenord

Ett användarnamn får vara högst 190 tecken (`422`). Ett nytt lösenord ska vara minst 8 tecken och
högst 72 byte i UTF-8 (`å`, `ä` och `ö` tar två byte), annars `400`. Ett längre lösenord som
sparats tidigare går fortfarande att logga in med; bara de första 72 byten jämförs.

---

## API-översikt

### Resor

| Metod | Endpoint | Beskrivning |
|-------|----------|-------------|
| `POST` | `/trips` | Skapa resa (komplett) |
| `POST` | `/trips/start` | Starta resa |
| `POST` | `/trips/finish` | Avsluta pågående resa |
| `GET` | `/trips?vehicle=ABC123&include_active=false` | Lista resor, högst de 500 senaste. Båda parametrarna kan utelämnas. `vehicle` är ett regnummer; `include_active=false` utelämnar pågående resor |
| `PUT` | `/trips/{id}` | Uppdatera resa |
| `DELETE` | `/trips/{id}` | Ta bort resa |

Tider med tidszon räknas om till UTC innan de sparas; en tid utan tidszon tolkas som UTC.
Sluttid före eller lika med starttiden, slutmätarställning under startvärdet och negativ
sträcka ger `400`. `PUT` ersätter hela resan, så utelämnad sträcka räknas om från
mätarställningarna eller blir tom.

Mätarställningar och sträckor får vara högst 10 000 000 km, och en mätarställning inte negativ.
Regnr får vara högst 32 tecken, förarens namn 190 och syfte och adresser 10 000. Ett värde utanför
gränserna, ett tal som inte är ändligt (`NaN`, `Infinity`) eller en tid som inte går att räkna om
till UTC ger `422`, och inget sparas. Svaret pekar ut fältet men upprepar inte värdet:
`{"detail": [{"type": "...", "loc": ["body", "purpose"], "msg": "..."}]}`. Sparade värden utanför
gränserna visas och exporteras som förut, men måste rättas när resan eller mallen sparas om.

Textfälten i en JSON-kropp och parametern `vehicle` får inte innehålla NUL-tecken (`422`).
Det gäller inte `force_data_json`.

### Mallar

| Metod | Endpoint | Beskrivning |
|-------|----------|-------------|
| `GET` | `/templates` | Lista mallar |
| `POST` | `/templates` | Skapa mall |
| `PUT` | `/templates/{id}` | Uppdatera mall |
| `DELETE` | `/templates/{id}` | Ta bort mall |

Förvald sträcka får vara 0 till 10 000 000 km. Namn och förare får vara högst 190 tecken, regnr 64
och syfte och adresser 10 000, annars `422`.

### Export

| Metod | Endpoint | Beskrivning |
|-------|----------|-------------|
| `GET` | `/exports/journal.pdf?year=2025` | PDF-rapport |
| `GET` | `/exports/journal.csv?year=2025` | CSV-export |

År och datum i exporten följer svensk tid (`Europe/Stockholm`): en resa som startar 00:30 den
1 januari hör till det nya året. Utan `year` ger PDF:en innevarande år och CSV:en alla år.
`year` ska vara 1 till 9998, annars `422`.

### Admin

| Metod | Endpoint | Beskrivning |
|-------|----------|-------------|
| `GET` | `/admin/users` | Lista användare |
| `POST` | `/admin/users` | Skapa användare |
| `DELETE` | `/admin/users/{id}` | Ta bort användare (`409` om den har resor, mallar, API-token (även återkallade) eller sparade inställningar, t.ex. för HA) |

### Home Assistant

| Metod | Endpoint | Beskrivning |
|-------|----------|-------------|
| `POST` | `/integrations/home-assistant/poll` | Hämta mätarställning |
| `POST` | `/integrations/home-assistant/force-update-and-poll` | Force update + hämta |
| `GET` | `/settings` | Hämta HA-inställningar |
| `PUT` | `/settings` | Uppdatera HA-inställningar |

De två `POST`-anropen kräver en JSON-kropp, minst `{}`.

I `PUT /settings` får entitet, force-domän och force-tjänst vara högst 255 tecken, regnr 64 och
adress och token 10 000, annars `422`. Regnr sparas med versaler och får även då vara högst 64
tecken, annars `400`. `force_data_json` får som JSON vara högst 10 000 tecken, inte nästlad hur
djupt som helst och inte innehålla ogiltiga Unicode-tecken, annars `400`.

HA-token får bara innehålla utskrivbar ASCII (blanktecken före och efter en sparad token tas
bort). Annars svarar API:t `400`, både när den sparas och när den används, även för `HA_TOKEN`.
`wait_seconds` i force-anropet är 35 om inget anges och får vara 0 till 120, annars `422`.

### Övrigt

| Metod | Endpoint | Beskrivning |
|-------|----------|-------------|
| `GET` | `/health` | Hälsokontroll (inkl. DB) |
| `POST` | `/auth/change-password` | Byt lösenord |
| `GET` | `/auth/me` | Aktuell användare |

---

## Home Assistant (exempel)

Svarar HA inte i tid ger API:t `504`; går HA inte att nå, svarar med fel eller inte med
ett tal blir det `502`. Detsamma gäller en mätarställning under 0 eller över 10 000 000 km.

`HA_TOKEN` används bara mot `HA_BASE_URL`. Den som sparar en egen adress under *Inställningar*
måste också spara en egen token, annars svarar API:t `400`.

### Bilar utan Home Assistant

HA-inställningen gäller **en** användare, inte ett fordon. Kör du flera bilar
där bara en finns i Home Assistant, fyll i **Gäller regnr** under
*Inställningar*. Då hämtas mätarställningen bara för den bilen, och övriga
fylls i för hand.

Lämnas fältet tomt gäller kopplingen alla fordon — vilket betyder att en resa
med fel bil får den kopplade bilens mätarställning inskriven i journalen, tyst.
Är fältet ifyllt svarar API:t 409 på anrop som gäller en annan bil, och
webben ber om siffran i stället för att avsluta resan med 0 km.

Webben ber om siffran även när Home Assistant inte svarar eller inte är
inställt: den visar varför och sparar ingenting förrän fältet är ifyllt. Går
mätaren inte att läsa av kan en pågående resa avslutas utan slutvärde under
*Redigera*, genom att sätta Sluttid och spara. API:t godtar fortfarande resor
utan mätarställning, så automationer påverkas inte.

`secrets.yaml` (`!secret` ersätter alltid ett helt värde, så här står hela adresserna och hela
`Bearer <token>`):
```yaml
korjournal_auth: "Bearer <DIN_PAT_TOKEN>"
korjournal_force_url: http://<SERVER_HOST>:8080/integrations/home-assistant/force-update-and-poll
korjournal_trips_url: http://<SERVER_HOST>:8080/trips
```

`configuration.yaml`:
```yaml
rest_command:
  kj_force_update:
    url: !secret korjournal_force_url
    method: POST
    headers:
      Authorization: !secret korjournal_auth
      Content-Type: "application/json"
    payload: "{}"
    timeout: 180

  kj_create_trip:
    url: !secret korjournal_trips_url
    method: POST
    headers:
      Authorization: !secret korjournal_auth
      Content-Type: "application/json"
    payload: |
      {
        "vehicle_reg": {{ car_reg | tojson }},
        "started_at": "{{ now().isoformat() }}",
        "ended_at": "{{ (now() + timedelta(hours=1)).isoformat() }}",
        "start_address": {{ start_addr | tojson }},
        "end_address": {{ end_addr | tojson }},
        "start_odometer_km": {{ start_odo }},
        "end_odometer_km": {{ end_odo }},
        "business": true,
        "purpose": {{ purpose | tojson }},
        "driver_name": {{ driver | tojson }}
      }
```

Variablerna i mallen (`car_reg`, `start_odo`, `end_odo`, `purpose`, `start_addr`, `end_addr` och
`driver`) skickar du som `data` när du anropar `rest_command.kj_create_trip`. `business` är `true`
för tjänsteresa och `false` för privat.

Uppdateringen av mätarställningen kan ta upp till 165 sekunder. Utan `timeout` avbryter Home
Assistant efter 10 sekunder.

HA-inställningar (URL, token, odometer-entity) kan konfigureras per användare i webbens **Settings**-sida.

---

## Tester

API-testerna kör mot en riktig MariaDB, som i drift. Du behöver Docker och Python 3.12 eller senare.
Skapa en virtuell miljö en gång:

```bash
python3 -m venv .venv
.venv/bin/pip install -r api/requirements-dev.txt
```

Kör sedan sviten med ett kommando. Argumenten går vidare till pytest:

```bash
PYTHON=.venv/bin/python scripts/test-api.sh
PYTHON=.venv/bin/python scripts/test-api.sh -k resor
```

Skriptet startar en tillfällig MariaDB-container och tar bort den efteråt. Driftens databas och
Home Assistant rörs inte: testerna läser varken `DATABASE_URL` eller `HA_*`. CI kör samma svit
på varje PR.

`api/tests/test_readme.py` provar vägarna, curl-exemplen och Home Assistant-exemplen i den här
filen mot API:t, så en ändring här eller i API:t kan göra sviten röd.

---

## Felsökning

- **401 Unauthorized** – kontrollera `Authorization: Bearer <token>`.
- **CORS-fel** – webben anropar API:t på samma origin och behöver ingen CORS. `PUBLIC_ORIGIN` i
  `.env` är bara appens egen adress. Anropar en annan webbsida API:t direkt, lägg till dess adress
  i slutet av `CORS_ORIGINS` under `api` i `docker-compose.yml`, och även i
  `docker-compose.prod.yml` om du använder den (dess rad går före). Adresserna skiljs med komma,
  utan mellanslag och utan avslutande `/`. Kör sedan `docker compose up -d` med samma `-f` som förut.
- **DB/migration** – ett fel om en kolumn som saknas, eller en varning i loggen om att
  mätarställningar avrundas, betyder att databasen inte är uppgraderad, se
  [Uppgradera](#uppgradera).
- **HA-integration** – kontrollera token (din egen under *Inställningar*, annars `HA_TOKEN`) och
  nätverksåtkomst från API-containern.

---

## Licens

MIT

Typsnittet Liberation Sans i `api/app/fonts/` har en egen licens, SIL OFL 1.1: se [LICENSE](api/app/fonts/LICENSE).
