# Design issue-19: ingen resa utan mätarställning i tysthet

Radnummer avser `77d6168`. Stämmer med specen i `.scratch/issue-19/` efter PO:s beslut i runda 2 (`dialog.md`).

## Nuläge

Allt sitter i `web/app/page.tsx`.

- `haPollOdometerNoForce` och `haForceUpdateAndPoll` (212, 223) gör varje fel till `null`: nätfel, 4xx, 5xx och svar som inte är JSON. Orsaken försvinner där.
- `startTrip` (235) frågar poll, sedan force. `finishTrip` (266) frågar force, sedan poll. Är värdet fortfarande `null` skickas resan ändå, utan fältet.
- Bara `!haCoversVehicle(reg)` (245, 275) stoppar, med en `alert`.
- API:t ger redan begripliga fel på svenska i `detail`: 502 och 504 (`api/app/main.py`, `ha_request`, `ha_poll`), 409 för fel bil. Undantag: 400 `HA Base/Token/Entity not configured` på engelska.
- `POST /trips/start` och `/trips/finish` godtar en resa utan mätarställning. **Det ska de fortsätta göra:** HA-automationerna använder det, och `backfill_previous_end_odometer` fyller i slutet när nästa resa startar. Ingen ändring i API, databas eller migrationer.

**Mätt fel i samma kedja** (`spikes/proxy-tidsgrans.sh`, driftens image): webbens `/api`-rewrite bryter efter 30 s med 500 `Internal Server Error` i klartext. `force-update-and-poll` sover alltid 35 s och kan därför aldrig lyckas den vägen (direkt mot webben på LAN). `finishTrip` faller då tyst tillbaka till en vanlig poll, som kan ge det gamla värdet från före resan. Genom nginx-grinden gäller i stället nginx förvalda 60 s.

## Beslut

### Avläsning och spärr (`page.tsx`)

1. **Värdets källa**, i den här ordningen:
   1. ifyllt fält: används direkt, HA frågas inte
   2. bara avslut: `activeTrip.end_odometer_km` finns redan. Skicka avslutet **utan** `end_odometer_km`, API:t behåller då det sparade värdet (`finish_trip`). HA frågas inte. Gäller även en bil som inte är den kopplade
   3. `!haCoversVehicle(reg)`: stopp med dagens `alert`, oförändrat
   4. HA
2. **En funktion för avläsningen** ersätter de två hjälparna: tar regnr och ordning, returnerar `{ km }` eller `{ fel }`, kastar aldrig. Ordningen behålls: start frågar poll sedan force, avslut force sedan poll. Faller båda visas **pollens** fel. Lyckas den ena visas inget fel.
3. **Kommer inget värde skickas inget.** Kortet visar felet och ber om mätarställningen, i befintlig `.alert-error` med `role="alert"`, och fältet får fokus. Vid avslut nämns också att resan kan avslutas utan värde under Redigera. Ingen knapp och ingen dialog för att spara ändå. Nytt tryck med tomt fält frågar HA igen.
4. **Osäkert sparande.** Uteblivet svar eller 5xx på start och avslut: webben säger att det är osäkert om resan sparades och ber föraren ladda om och kontrollera. Servern kan ha hunnit spara, och webbens proxy svarar 500 när den bryter. 4xx betyder att inget sparades och visas i `alert` med regnr. En gemensam `sparaResa` för båda.

### Fälten hör till en resa (`page.tsx`)

5. `startOdo` töms efter lyckad start, `endOdo` efter lyckat avslut. Avslutet tömmer också `startOdo` (ett tappat startsvar kan ha lämnat värdet kvar). Mätarfälten på korten är spärrade medan start eller avslut pågår.
6. **Ett försök hör till en resa (avslut, resans id) eller ett regnr (start).** Kortet har samma sorts nyckel. Byts den töms felrutan, och `endOdo` när resans id ändras. Startfältet töms **inte** när `vehicle` ändras: en mall sätter bilen efter att värdet kan ha fyllts i.
   Svaret kan dröja över en minut. När felet kommer jämförs försökets nyckel med kortet som visas då, genom en ref eftersom den pågående funktionen har de gamla värdena. Samma nyckel: felruta på kortet, och fältet får fokus först när det är öppet igen. Annan nyckel: `alert` med regnr och ingen flytt av fokus, så att inget fel blir tyst eller hamnar på fel resa. Listan hämtas av samma skäl om för det filter som gäller när svaret kommer.
7. Kortet för pågående resa läser bara `activeTrip.start_odometer_km`, annars `–`. Även "Km" räknas därifrån, inte från `startOdo` (479-480).
8. **`DecimalInput`:** en tolkningsfunktion tar bort alla blanksteg (`/\s/g`, som även tar hårt och smalt mellanslag) och byter komma mot punkt. Den används på **båda** ställena, `onChange` och effekten, annars skrivs `12 345` om medan föraren skriver. Gäller även Redigera.

### Feltexter (ny fil `web/app/api.ts`)

9. En funktion, `felText(r: Response): Promise<string>`:
   - `detail` som text: texten. `HA Base/Token... not configured` (två varianter, 400) blir `Home Assistant är inte fullständigt inställt`
   - `detail` som lista (422): fältnamn och `msg`, aldrig `input`
   - annars `error` (så svarar hastighetsgränsen, 429)
   - annars, även när svaret inte är JSON: `HTTP <status>`

   Uteblivet svar har en egen gemensam text i samma fil, `INGEN_SERVER`. Alla fem sidorna använder båda.

   Ticket 01 använder den i avläsningen och på fyra ställen i `page.tsx`. Ticket 02 använder den i `templates` (2), `admin` (2), `settings` (1, plus felgrenen i de två testknapparna) och `login` (1). `fetchAuth` ligger kvar i sina kopior: att slå ihop dem behövs inte för kraven.

### Proxyn (`web/next.config.js`)

10. `experimental: { proxyTimeout: 180_000 }`: force kan ta 165 s enligt README. Följd: hänger HA helt väntar föraren cirka 70 s i stället för 40 innan webben ber om värdet.

### Alternativ som valdes bort

| Alternativ | Varför inte |
|---|---|
| Knapp `Avsluta utan mätarställning` i felrutan | Mer tillstånd, och risk att den gäller fel resa. Redigera kan redan avsluta utan värde |
| `confirm()`: OK = spara utan värde | Minst kod, men den riskabla vägen blir förvalet i en dialog man klickar bort av vana, och fältet går inte att fylla i medan den visas |
| API:t kräver mätarställning | Bryter HA-automationerna och backfill |
| Ta bort `haCoversVehicle`, låt API:ts 409 styra | Mindre kod, men ändrar ett beteende som README beskriver och som ingen klagat på |
| Skriva ut `r.text()` i avläsningen | Rå JSON, det som issuet vill bort från |

Ingen ADR: allt är lokalt och lätt att ändra.

## Sömmar och bevis

En söm: **webbläsaren mot byggd web-image, med riktigt API och låtsas-HA** (`api/tests/fake_ha.py`). Det enda ställe där "inget skickades" och "resan pågår fortfarande" syns på riktigt. Beviset är att `GET /trips?include_active=true` läses tillbaka.

- Utgå från `.team/issue-15/prov/kor.sh`. Lägg API och prov i webbcontainerns nätrymd och ge webbcontainern aliaset `korjournal-api`. Då når API:t låtsas-HA, som bara lyssnar på 127.0.0.1. Adress och token sparas med `PUT /settings`.
- Låtsas-HA med status 500 ger fel direkt på både force och poll: inga 35 s att vänta.
- Fel som inte är JSON och nätfel: `page.route` på `/api/integrations/**`. Räkna `POST /trips/finish` där.
- Punkt 10 kräver ett riktigt fall på drygt 35 s. Kör det parallellt med resten.
- Chromium för alla fall. WebKit för avslut med HA-fel, ifyllt värde, avslutad, och för start: appen körs som PWA på iPhone.

**Bestående test: inte i den här sprinten** (R12 i `risks.md`, accepterad). Webben har varken testverktyg eller webbläsare i CI. Ett enhetstest av `felText` skulle inte bli rött om sidan sparar tomt igen. Ett CI-steg med API, låtsas-HA och Playwright är större än hela ändringen och eget arbete. Risken skrivs i rapporten, och backloggens rad om CI får det här fallet som skäl.

Baslinje: kör avslutsfallet på `77d6168` först, det ska bli rött.

## Tickets

1. **Start och avslut:** punkt 1-8 och 10, samt `felText` använd i `page.tsx`.
2. **Felsvar i klartext på övriga sidor:** `felText` på `templates`, `admin`, `settings`, `login`. Blockeras av 1.

Dokument: `CHANGELOG.md` under Unreleased (web-imagen måste byggas om och driftsättas) och README-avsnittet "Bilar utan Home Assistant", som ska säga att webben ber om värdet även när HA inte svarar.

## Paketet

- **#20: nej.** Validering av indata i API:t, främst `api/app/main.py`. Ingen gemensam kod. `felText` klarar redan de 422-svar som #20 inför.
- **#21: nej.** PDF-exporten, `api/app/pdf.py`. Ingen gemensam kod.

## Backloggen

| Fynd | Vad som händer |
|---|---|
| issue-15: utgången session ger 401 i stället för inloggningen | Kvar. Alla sidors hämtningar berörs, inte bara dessa. Vid avläsningen visas 401-felet, resan sparas inte |
| issue-15: resa kortare än en minut går inte att redigera (`saveEdit`) | Kvar, annan funktion. Provets resor måste tåla det |
| issue-15: React #418 vid årsskifte (`page.tsx`, `year`) | Kvar. Kan ge konsolfel i provet, räkna inte det som rött |
| issue-15: Node 20 och `sharp` i web-imagen | Kvar, driftfrågor |
| issue-15: CI provar inte hur webben beter sig | Kvar, kompletteras med det här fallet |
| issue-18: Milersättning räknar i UTC, och bara 500 resor | Kvar. `reseavdrag/page.tsx` ändras inte |
| issue-17: orimligt stora km-värden | Kvar, hör till #20 |
| issue-23: felsökningen för HA nämner bara `HA_TOKEN` | Kvar, annan README-del |

Nytt förslag vid avslutningen (medel): nginx-grinden (`scripts/deploy-access.sh`, `/api/`) saknar `proxy_read_timeout` och bryter efter 60 s. Kräver driftsättning av nginx, alltså inte i den här sprinten.

## Verifiering

`ci.yml` har inga `paths`-filter: båda jobben körs på varje PR. `docker-publish.yml` körs bara på `v*`-taggar. Allt körs från repots rot.

CI-jobbet `web` (mapp `web/`: `npm ci`, `npm run build`; bygget är också typkontrollen, lint finns inte):

```bash
timeout 600 docker run --rm --name korjournal-issue19-ci --memory 4g -v "$PWD/web:/src:ro" \
  -e NEXT_TELEMETRY_DISABLED=1 -e NEXT_PUBLIC_API_URL=/api node:20-alpine sh -c \
  'cp -r /src /w && cd /w && rm -rf node_modules .next && npm ci && npm run build'
```

CI-jobbet `api` (mapp `api/`: `pip install -r requirements-dev.txt`, `../scripts/ci-smoke.sh`, `python -m pytest`):

```bash
python3 -m venv ~/.cache/korjournal-issue19/venv
~/.cache/korjournal-issue19/venv/bin/pip install -q -r api/requirements-dev.txt
NAMN=korjournal-issue19-pytest PYTHON=~/.cache/korjournal-issue19/venv/bin/python scripts/test-api.sh
```

`ci-smoke.sh` körs i egen container mot en egen MariaDB, som i `.team/issue-13/design.md` (raderna under "CI-jobbet `api`") med prefixet `korjournal-issue19`. Då är 8080 ledig och driften rörs inte.

Starta appen: imagerna byggs med `docker build ./web` och `docker build ./api` och startas som i `.team/issue-15/prov/kor.sh`, aldrig med repots compose-filer (de har driftens namn och portar).
