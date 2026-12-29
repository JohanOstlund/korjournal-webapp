# Design issue-19: ingen resa utan mätarställning i tysthet

Radnummer avser `77d6168`. Förslag efter runda 1: punkter märkta **(PO)** väntar på PO:s svar.

## Nuläge

Allt sitter i `web/app/page.tsx`.

- `haPollOdometerNoForce` och `haForceUpdateAndPoll` (212, 223) gör varje fel till `null`: nätfel, 4xx, 5xx och svar som inte är JSON. Orsaken försvinner där.
- `startTrip` (235) frågar poll, sedan force. `finishTrip` (266) frågar force, sedan poll. Är värdet fortfarande `null` skickas resan ändå, utan fältet.
- Bara `!haCoversVehicle(reg)` (245, 275) stoppar, med en `alert`.
- API:t ger redan begripliga fel på svenska i `detail`: 502 och 504 (`api/app/main.py`, `ha_request`, `ha_poll`), 409 för fel bil. Undantag: 400 `HA Base/Token/Entity not configured` på engelska.
- `POST /trips/start` och `/trips/finish` godtar en resa utan mätarställning. **Det ska de fortsätta göra:** HA-automationerna använder det, och `backfill_previous_end_odometer` fyller i slutet när nästa resa startar. Ingen ändring i API, databas eller migrationer.

**Mätt fel i samma kedja** (`spikes/proxy-tidsgrans.sh`, driftens image): webbens `/api`-rewrite bryter efter 30 s med 500 `Internal Server Error` i klartext. `force-update-and-poll` sover alltid 35 s och kan därför aldrig lyckas den vägen (direkt mot webben på LAN). `finishTrip` faller då tyst tillbaka till en vanlig poll, som kan ge det gamla värdet från före resan. Genom nginx-grinden gäller i stället nginx förvalda 60 s.

## Beslut

1. **En funktion för avläsningen** ersätter de två hjälparna: tar regnr och ordning, returnerar antingen `{ km }` eller `{ fel }`, kastar aldrig. Ordningen poll/force behålls för start respektive avslut. Felet som visas är alltid **pollens**: det är själva avläsningen, och force-felet kan vara proxyns textsvar.
2. **Kommer inget värde skickas inget.** Start- eller avslutskortet visar `Mätarställningen kunde inte hämtas: <fel>` och en uppmaning att fylla i den, i befintlig `.alert-error` med `role="alert"`. Fältet får fokus. Ett nytt tryck med tomt fält frågar HA igen, ett ifyllt värde används direkt.
3. **Fortsätt ändå (PO):** först när avläsningen misslyckats visas en andra knapp, `Avsluta utan mätarställning` / `Starta utan mätarställning`. Den skickar resan utan fältet och frågar inte HA igen.
4. Felrutan är ett enda tillstånd. Det nollas när en ny start eller ett nytt avslut börjar och när `vehicle` eller `activeTrip?.id` ändras, så att knappen aldrig gäller en annan resa än den som rutan handlar om.
5. **`haCoversVehicle` behålls** med dagens text och utan knappen i punkt 3 **(PO)**.
6. **Feltexter:** ny fil `web/app/api.ts` med en funktion, `felText(r: Response): Promise<string>`:
   - `detail` som text: texten
   - `detail` som lista (422): fältnamn och `msg`, utan `input` (kan innehålla det användaren skrev)
   - annars `error` (så svarar hastighetsgränsen, 429)
   - annars, även när svaret inte är JSON: `Servern svarade med fel <status>`

   Används av avläsningen och på de tio ställen som visar rå text i dag: `page.tsx` 4, `templates` 2, `admin` 2, `settings` 1, `login` 1, samt felgrenen i `Testa Poll`/`Testa Force`. `fetchAuth` ligger kvar i sina kopior: att slå ihop dem behövs inte för kraven.
7. **Nätfel på själva sparandet** fångas i start och avslut och visas. I dag försvinner det (`try`/`finally` utan `catch`).
8. **Fälten töms efter avslut (PO):** `startOdo` och `endOdo` ligger kvar i dag. Startas nästa resa utan omladdning är fältet redan ifyllt med förra resans **start**, HA frågas aldrig och fel värde sparas. Två rader i `finishTrip`.
9. **Proxyns tidsgräns (PO):** `experimental: { proxyTimeout: 180_000 }` i `web/next.config.js` (force kan ta 165 s enligt README). Följd: hänger HA helt väntar föraren cirka 70 s i stället för 40 innan webben ber om värdet.

### Alternativ som valdes bort

| Alternativ | Varför inte |
|---|---|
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
- Punkt 9 kräver ett riktigt fall på drygt 35 s. Kör det parallellt med resten.
- Chromium för alla fall. WebKit bara för avslut med HA-fel, ifyllt värde, avslutad: appen körs som PWA på iPhone.

**Bestående test: inte i den här sprinten (rekommendation, testaren äger beslutet).** Webben har varken testverktyg eller webbläsare i CI. Ett enhetstest av `felText` skulle inte bli rött om sidan sparar tomt igen. Ett CI-steg med API, låtsas-HA och Playwright är större än hela ändringen och eget arbete. Risken skrivs i rapporten, och backloggens rad om CI får det här fallet som skäl.

Baslinje: kör avslutsfallet på `77d6168` först, det ska bli rött.

## Tickets (förslag, två)

1. **Start och avslut:** punkt 1-5, 7-9 och `felText`, använd i `page.tsx`.
2. **Felsvar i klartext på övriga sidor:** `felText` på `admin`, `templates`, `settings`, `login`. Blockeras av 1. Går att stryka utan att 1 påverkas.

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
| issue-23: felsökningen för HA nämner bara `HA_TOKEN` | Kvar, annan README-del. PO får gärna ta med den: en rad |

Nytt, om PO godtar punkt 9: nginx-grinden (`scripts/deploy-access.sh`, `/api/`) saknar `proxy_read_timeout` och bryter efter 60 s. Kräver driftsättning av nginx, alltså eget förslag och inte den här sprinten.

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
