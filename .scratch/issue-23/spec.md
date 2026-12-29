# Spec: README och exemplen stämmer med API:t (issue #23)

Status: ready-for-agent

## Problem Statement

Den som sätter upp en automation efter README får fel: vägar som inte finns, frågeparametrar som ignoreras, ett svar som ser annorlunda ut och Home Assistant-exempel som nekas. Repot har dessutom ett skript, en Postman-samling och ett förbättringsdokument som säger sådant som inte längre stämmer.

## Solution

README:s vägar, parametrar och exempel fungerar som de står, med egna värden ifyllda. Ett test håller dem så. De döda filerna tas bort. API:t ändras inte.

## User Stories

1. Som den som sätter upp en automation vill jag att varje väg och parameter i README finns, så att jag slipper läsa koden.
2. Som den som sätter upp en automation vill jag att inloggningsexemplen går att köra och att svaret ser ut som README säger.
3. Som Home Assistant-användare vill jag kunna klistra in `secrets.yaml` och `configuration.yaml`, fylla i mina värden och få en resa sparad.
4. Som Home Assistant-användare vill jag att uppdateringen av mätarställningen får vänta så länge API:t behöver.
5. Som driftansvarig vill jag att felsökningen och installationen anger rätt variabler.
6. Som läsare av repot vill jag inte hitta exempel och dokument som är fel.
7. Som utvecklare vill jag att ett test blir rött när API:t eller README ändras så att de går isär.

## Implementation Decisions

- Skiljer sig text och API rättas texten. Inga nya parametrar eller vägar.
- README rättas enligt inventeringen i designen: HA-inställningarnas väg, parametrarna för `GET /trips` (och gränsen 500), svaret från `/auth/token`, variabelblocket före första exemplet, obligatorisk JSON-kropp för HA-anropen, `ACCESS_PEOPLE`, CORS-rådet (webben behöver ingen CORS, `PUBLIC_ORIGIN` är appens egen adress, en annan webbsidas adress läggs i `CORS_ORIGINS` i compose-filerna, inte i `.env`), sessionstidens förval, att SQLite-datan inte överlever `docker compose down`, och att kolumnskriptet bara gäller MariaDB.
- Versionslistan överst ersätts av en länk till CHANGELOG. README förblir på svenska och blir ingen fullständig API-referens.
- HA-exemplet: `!secret` står ensamt som helt värde, `secrets.yaml` har hela URL:er och hela `Bearer <token>`, uppdateringsanropet har kropp `{}`, `Content-Type` och timeout 180 s, resans kropp har API:ts fältnamn och fritext går genom `tojson`.
- Förbättringsdokumentet, skriptet som skapar exempelresor och Postman-samlingen tas bort.
- CHANGELOG får en kort rad under `[Unreleased]` om rättade exempel och borttagna filer.
- Bara platshållare i exempel. Repot är publikt.
- Medan PR #28 är öppen rörs inte exporttabellen, felsökningsraderna om HA-integration och PDF, eller testsvitens gemensamma fixturer.

## Testing Decisions

- En söm: HTTP mot den riktiga API-processen, samma som resten av sviten. Testet läser README, så att exemplen provas som de står. Bara adress, lösenord och token byts.
- Ett anrop räknas inte som bevisat av statuskoden ensam: parameternamn jämförs mot `/openapi.json` och det som skrivs läses tillbaka.
- Testet blir rött om det inte hittar några vägar eller exempelblock.
- HA-mallen renderas med Jinja och skickas med en API-token. Uppdateringen går mot sviten låtsas-HA. Nytt testberoende: `jinja2`, och `PyYAML` skrivs ut.
- Installationsraderna (`ACCESS_PEOPLE`, CORS, SQLite) kontrolleras en gång, utan bestående test.
- Prov körs aldrig mot driften.

## Out of Scope

Ändringar i API:t och webben, `make migrate` (#17), Makefile, `delete_all_trips.sh`, `api/alembic/README.md` och prov i en riktig Home Assistant.

## Acceptanskriterier

1. Given README, when varje `METOD /väg` med frågeparametrar jämförs mot `/openapi.json`, then finns alla. HA-inställningarna står som `GET`/`PUT /settings`, och `GET /trips` anger `vehicle` och `include_active`.
2. Given ett nytt API och README:s variabelblock, when curl-exemplen för `/auth/login` och `/auth/token` körs i ordning uppifrån, then svarar båda 200, och svarsexemplet har nycklarna `ok`, `user.username` och `access_token`, varken `token_type` eller `expires_in`.
3. Given README:s `secrets.yaml` och `kj_create_trip` med `car_reg="ABC123"`, `start_odo=12345`, `end_odo=12420`, `purpose='Möte "A"'`, when payloaden renderas och skickas med en API-token, then blir svaret 200 och resan läses tillbaka med samma regnr, mätarställningar och syfte, `business` sant och sträckan 75.
4. Given `kj_force_update` och ett konto kopplat till en låtsas-HA, when anropet skickas som exemplet anger, med `wait_seconds` 0, then blir svaret 200 och exemplets `timeout` är minst 165.
5. Given README:s HA-YAML, when den läses, then är varje `!secret` en tagg för ett helt värde och ingen sträng innehåller texten `!secret`.
6. Given en ändrad README där en väg heter `/integrations/home-assistant/settings`, eller där exempelblocken inte hittas, when testet körs, then blir det rött.
7. Given repot efter ändringen, then finns inte `IMPROVEMENTS.md`, `scripts/populate_trips.sh` eller Postman-samlingen, och inget utanför `.team/`, `.scratch/` och CHANGELOG hänvisar till dem.
8. Given README, then nämns `ACCESS_PEOPLE` för grindens personer, inte `PEOPLE` i skriptet, och CORS-felsökningen hänvisar inte till `CORS_ORIGINS` i `.env`.

## Antaganden att verifiera

- Ingen privat rutin använder `populate_trips.sh`, Postman-samlingen eller förbättringsdokumentet. Allt går att hämta ur git.
- Home Assistant tolkar YAML-exemplet som dess dokumentation säger (`!secret` som helt värde, `timeout` på `rest_command`). HA självt provas inte.

## Further Notes

"PDF kräver year" i felsökningen är fel men tas bort av PR #28 och undantas här.
