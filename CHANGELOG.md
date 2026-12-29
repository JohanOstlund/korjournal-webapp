# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]
### Security
- **Webben går på Next.js 16 och React 19** (tidigare Next.js 14.2.10 och
  React 18), en linje som får säkerhetsrättelser. `npm audit --omit=dev`
  flaggar ingenting (mätt 2026-12-28).
- Den oanvända bildoptimeringen (`/_next/image`) är avstängd.
- **Den gemensamma `HA_TOKEN` skickas bara till `HA_BASE_URL`.** Tidigare
  skickades den även till en egen Home Assistant-adress som en användare sparat
  utan egen token. En egen adress kräver nu en egen token, annars svarar API:t
  `400`. Uppgradera, och byt `HA_TOKEN` om du inte litar på alla med ett konto.
- **PDF-exporten hämtar aldrig adresser som står i fritext.**

### Added
- **Förra resans slutmätarställning fylls i när nästa resa startar**, om den
  saknas. Bilens mätare kan dröja en timme, och bilen står still mellan resorna.
  Gäller samma användare och bil, och bara om värdet inte är lägre än förra
  resans start.

### Fixed
- **Orimliga värden i resor och mallar ger `422` i stället för `500`** eller att
  de sparas. Mätarställning och förvald sträcka ska vara 0 till 10 000 000 km,
  en resas sträcka högst 10 000 000 km, bara ändliga tal, och texter får en
  maxlängd (se [README](README.md#resor)). Ett valideringsfel (`422`) har kvar
  `type`, `loc` och `msg`, men upprepar inte längre det skickade värdet
  (`input`, `ctx`, `url`). Sparade värden läses och exporteras som förut.
- **Orimliga värden i export, API-token och konton ger `400` eller `422` i
  stället för `500`.** Exportens `year` ska vara 1 till 9998 (`year=0` i CSV gav
  tidigare alla år: utelämna `year` i stället), `expires_days` högst 36500,
  tokennamn och `scope` högst 100 tecken, användarnamn högst 190. Ett nytt
  lösenord får vara högst 72 byte; längre lösenord som sparats tidigare går att
  logga in med. Fälten för Home Assistant har också fått maxlängder, och NUL-tecken
  nekas i textfälten i en JSON-kropp (inte `force_data_json`) och i parametern
  `vehicle` (se [README](README.md#autentisering)).
- **Home Assistant: oanvändbar token och orimliga värden ger ett begripligt
  fel.** En token med annat än utskrivbar ASCII ger `400` när den sparas och när
  den används. En mätarställning under 0 eller över 10 000 000 km ger `502`.
  `wait_seconds` ska vara 0 till 120. I inställningarna får entitet, force-domän
  och force-tjänst vara högst 255 tecken, regnr 64, adress, token och
  `force_data_json` 10 000. `HA_TOKEN` trimmas.
- **En mall kan inte längre ändras till ett tomt namn som en annan mall redan har**
  (`400` i stället för `500`).
- **En mall räknas inte längre som sin egen dubblett** när namnet bara byter
  skiftläge eller blanksteg.
- **Webben sparar ingen resa utan mätarställning i tysthet.** Gav Home Assistant
  inget värde och fältet var tomt startades eller avslutades resan ändå. Nu
  sparas ingenting: webben visar varför och ber om mätarställningen. En pågående
  resa kan fortfarande avslutas utan värde under Redigera, och API:t är
  oförändrat. **Web-imagen måste byggas om och driftsättas.**
- Förra resans start- och slutvärde ligger inte längre kvar i fälten.
- `12 345` i ett mätarfält sparades som 12.
- Force-update direkt mot webben (utan nginx) bröts alltid efter 30 sekunder.
- Felsvar på startsidan, mallar, inställningar, admin och inloggningen visas som
  text i stället för rå JSON. Får mallar, inställningar, admin eller inloggningen
  inget svar säger sidan att servern inte gick att nå.
- Får start eller avslut inget svar, eller ett serverfel (5xx), säger webben att
  det är osäkert om resan sparades och ber dig ladda om och kontrollera.
- Får spara eller ta bort under Redigera inget svar säger webben att det är
  osäkert om det gick igenom.
- Mätarfälten är spärrade medan start eller avslut pågår. Byter du resa eller sida
  under tiden visas ett eventuellt fel i en ruta med regnumret.
- **Mätarställningar från 100 000 km avrundades.** 123456,7 lästes som 123457,
  och sträckan i en avslutad resa kunde bli upp till en kilometer fel. Km-värden
  sparas nu med dubbel precision (bara MariaDB och MySQL var drabbade).
  **Uppgraderingen krävs:** hämta den nya imagen, säkerhetskopiera, stoppa API:t,
  kör `alembic upgrade head` ur imagen och starta, se
  [Uppgradera](README.md#uppgradera). Migrationen tar fram de decimaler som varit
  dolda: under 100 000 km läses värdena som förut, från 100 000 km avrundas de
  till en decimal. **Sparade sträckor räknas inte om**, så en gammal resa kan
  visa mätarställningar vars skillnad inte är sträckan. Startas API:t mot en
  databas som inte uppgraderats loggas en varning. Marginalen som lät en resa
  avslutas strax under startvärdet är borta.
- **Mätarställningen från Home Assistant avrundas till en decimal** när den
  hämtas. En sensor kan ge många decimaler, som annars hade synts i listan, CSV
  och PDF. Värden som matas in avrundas inte.
- **En befintlig databas uppgraderas med ett kommando ur API-imagen.** Det går
  att köra på varje databas och flera gånger. `make migrate` och
  `scripts/migrate-ha-vehicle-reg.sh` är borttagna.
- **Exporten räknade år och datum i UTC.** En resa strax efter midnatt svensk tid
  fick gårdagens datum och kunde hamna i fel månadssumma eller fel års journal.
  CSV och PDF följer nu svensk tid, och PDF utan `year` ger innevarande år i
  stället för det år då API:t startades.
- **Orimliga resor sparades.** API:t svarar nu `400` på en sluttid före eller
  lika med starttiden, en slutmätarställning under startvärdet och en negativ
  sträcka, både när en resa skapas, ändras och avslutas. En äldre resa med slut
  före start måste rättas för att kunna sparas om.
- **Tider med tidszon sparades fel.** `10:00+02:00` sparades som 10:00; den
  räknas nu om till UTC (08:00). Redan sparade resor ändras inte. Att blanda tid
  med och utan tidszon gav ett serverfel.
- **Sträckan låg kvar** när mätarställningarna togs bort ur en resa.
- **API-token gick inte att skapa.** `POST /auth/tokens` svarade med serverfel.
- **Att ta bort en användare med data** gav ett serverfel. Nu kommer `409` med en
  förklaring, och inget raderas.
- **Värdet 0 blev tomt i CSV- och PDF-exporten**, för mätarställningar och sträcka.
- **`alembic upgrade head` gick inte att köra** på grund av ett importfel.
- **Fel från Home Assistant gav serverfel eller HA:s egen statuskod.** Nu kommer
  `504` om HA inte svarar i tid och `502` annars, med en förklaring. Ett värde
  som inte är ett tal skrivs aldrig in.
- **`<`, `>` och `&` i PDF-exporten** tolkades som formatering och kunde ge
  serverfel. Syfte, förare, adresser och regnr skrivs nu ut ordagrant.
- **PDF-exporten går att hämta även med mycket lång text.** En enda resa med
  syfte eller adresser som inte rymdes på en sida gav `500` för hela året. Den
  resan fortsätter nu på nästa sida, och sparade resor behöver inte kortas.
- **Latin, nutida grekiska och kyrilliska går att läsa i PDF-exporten.** Till
  exempel Ł och ź blev svarta rutor. PDF:en använder nu det medföljande
  typsnittet Liberation Sans (SIL OFL 1.1). Emoji och kinesiska blir
  fortfarande rutor. **API-imagen måste byggas om och driftsättas.**

### Notes
- En ny export kan skilja sig från en tidigare hämtad för resor nära midnatt.
- Sidan Milersättning räknar fortfarande år och resdagar i UTC och kan för resor
  nära nyår visa andra resor än exporten.
- API-imagen måste byggas om och driftsättas för att exporten ska ändras.
- Web-imagen måste byggas om och driftsättas för att ändringen ska gälla.
- Webben kräver nu minst Safari/iOS 16.4 eller Chrome, Edge eller Firefox 111.
  På äldre enheter kan sidan sluta fungera.

### Documentation
- README:s vägar, parametrar, inloggnings- och Home Assistant-exempel rättade så att de
  fungerar mot API:t. Har du kopierat HA-exemplet: byt ut det mot det nya.
- `IMPROVEMENTS.md`, `scripts/populate_trips.sh` och Postman-samlingen borttagna; de
  stämde inte med API:t. API:ts gränssnitt visas på `/docs`.

## [2.3.2] - 2026-11-06
### Fixed
- **Resor startade från Home Assistant avslutades utan slutmätarställning.**
  Webben frågade HA om regnumret i formulärets fält i stället för resans. En
  resa som startats via HA-knappen lämnar fältet tomt, så frågan gällde
  `"UNKNOWN"` och fordonslåset svarade 409 på både force- och vanlig poll.
  Webbens egen kontroll tittade samtidigt på resans regnr och såg inget fel —
  så resan sparades tyst med tomt slutvärde och utan distans. HA-anropen tar nu
  resans regnr.
- **Testknapparna för HA i Inställningar** skickade regnr `TEST` och fick därför
  alltid 409 när kopplingen var låst till en bil. De skickar nu inget regnr, så
  att låset inte gäller testet.

### Notes
- Force-inställningarna (`force_domain`, `force_service`, `force_data_json`)
  faller tillbaka på `HA_FORCE_*` i `.env` när användaren inte satt egna. Byter
  man bil och låser kopplingen till det nya regnumret men behåller
  env-fallbacken, väcker force-anropet fortfarande den gamla bilen. Avläsningen
  går mot rätt sensor, men värdet kan vara inaktuellt.

## [2.3.1] - 2026-11-05
### Fixed
- **Sluttiden gick inte att rensa från mobilen.** Ett `datetime-local`-fält går
  inte att markera och radera på iPhone, och knappen *Nollställ* i
  datumväljaren återställer till fältets ursprungsvärde — som React håller lika
  med det aktuella — så den gjorde ingenting. En resa som avslutats av misstag
  gick alltså inte att göra pågående igen. Redigeringsvyn har nu en egen
  **Rensa**-knapp bredvid Sluttid.
- **`deploy-access.sh` avbröt direkt med "saknar nginx"** för en vanlig
  användare: `nginx` ligger i `/usr/sbin`, som inte finns i en icke-roots PATH på
  Debian. Skriptet anropar bara nginx via sudo, så kontrollen gör det nu också.
- **Grindverifieringen mätte den gamla konfigurationen.** `systemctl reload`
  returnerar innan de gamla nginx-workerna slutat svara, så kontrollerna kördes
  mot vhosten som just ersatts och rapporterade en öppen grind. Skriptet väntar
  nu tills den nya konfigurationen svarar.
- `http2` flyttat från `listen`-direktivet; den gamla formen gav en
  varning i `nginx -t`-utdatan som såg ut som ett fel.

### Changed
- Värdnamnet och registreringsnamnen läses från `.env` (`PUBLIC_ORIGIN`,
  `ACCESS_PEOPLE`) i stället för att stå i det publika repot.

## [2.3.0] - 2026-08-31
### Added
- **Åtkomst utifrån bakom en engångsregistrerad cookie.** `scripts/deploy-access.sh`
  genererar en nginx-vhost med en `/enroll/<hemlighet>`-länk per person; enheter
  på LAN släpps förbi utan cookie och allt annat får 404. Grinden gäller både
  webben och `/api/`, och verifieras av skriptet från 127.0.0.1 (som med flit
  ligger utanför LAN-undantaget). Appens egen inloggning gäller fortfarande —
  grinden är ett lager utanpå den.
- **PWA för iPhone och Android.** Manifest, ikoner (192/512/maskable),
  apple-touch-icon, service worker och offline-sida. Navigeringar går alltid
  till nätet så att en utgången session ger inloggningssidan i stället för ett
  cachat skal; bara hashade byggartefakter och ikoner cachas.
- **Home Assistant kan låsas till ett regnr** (`ha_settings.vehicle_reg`, tomt =
  alla fordon som förut). Gäller anropet en annan bil svarar API:t 409 direkt i
  stället för att lämna ut den kopplade bilens mätarställning — och utan att
  först sova bort 35 sekunder i `force_update`.

### Fixed
- **Appen fungerade inte utifrån.** Webben anropade `http://<LAN-IP>:8080` från
  browsern, vilket är onåbart utanför hemmanätet och dessutom blockeras som
  mixed content på en https-sida. Nu går allt via `/api` på samma origin, med en
  Next-rewrite för den som når Next direkt på LAN. Ingen CORS inblandad längre.
- **nginx skickade `/api`-prefixet vidare till API:t**, som svarar på `/trips`,
  inte `/api/trips` — varje anrop blev 404. `proxy_pass` har nu avslutande slash.
- **Sessionen försvann så fort iOS dödade appen.** Cookien sattes utan `Max-Age`
  och var alltså en ren sessionscookie. Nu följer den JWT:ns livslängd
  (`ACCESS_TOKEN_EXPIRE_MINUTES`, höjd till 30 dagar).
- **`Secure` sattes efter en fast inställning** i stället för efter protokollet:
  antingen kastades cookien över LAN:ets http, eller skickades i klartext.
  Följer nu `X-Forwarded-Proto`.
- **`/auth/logout` raderade inte cookien** när den satts med `Secure`/`SameSite` —
  attributen måste matcha för att webbläsaren ska ta bort den.
- Mätarställningsfältet zoomade in på iOS vid fokus (inputs var 15px, gränsen är 16px).
- Byggets platshållare för API-URL:en ersattes bara i `.js`, inte i förrenderad
  `.html`, så den syntes i klartext tills sidan hydrerat.

### Notes
- `api/app/routes/auth.py` är död kod — den routern inkluderas aldrig, den
  skarpa inloggningen ligger i `main.py`. Rörd men återställd; värd att radera.
- Schemat sköts av `Base.metadata.create_all()`, som skapar tabeller men aldrig
  lägger till kolumner i befintliga. Den nya kolumnen läggs därför till med
  `scripts/migrate-ha-vehicle-reg.sh` (migrering `002` finns för den som kör alembic).

## [2.2.10] - 2026-07-11
### Fixed
- Web-imagen gick inte längre att bygga: `typescript`/`@types` saknades i
  `devDependencies` så Next försökte auto-installera dem under `next build`,
  vilket kraschar med nyare npm ("The \"id\" argument must be of type string").
  Nu explicita devDependencies och package-lock i synk.

## [2.2.9] - 2026-07-11
### Fixed
- `force-update-and-poll` gav 400 mot nyare kia_uvo-versioner som kräver `device_id`:
  ny env-variabel `HA_FORCE_DATA` (JSON) skickas som payload till force-tjänsten.
- Timeout mot HA höjd 20→60 s — kia_uvo:s force_update blockerar tills coordinatorn
  svarat, vilket kunde ta längre än 20 s och ge `ReadTimeout`.
- Efter force-anropet hämtas nu molncachen med `{domain}/update` innan sensorn läses av.
  Nyare kia_uvo uppdaterar inte odometer-entiteten vid force_update (den ber bara bilen
  ladda upp till molnet), vilket gav gammal mätarställning vid avläsning direkt efter resa.

## [2.0.0] - 2026-02-11
### Added
- `globals.css` design system med CSS custom properties och responsiva breakpoints.
- Mobilanpassad layout: kortvy för resor, mallar och användare på skärmar under 768px.
- Viewport meta-tag för korrekt rendering på mobil.
- Sticky navigation med tydlig aktiv-markering.
- Färgkodade knappar: grön (starta), röd (avsluta/ta bort), blå (spara), grå (sekundär).
- Badges för restyp (Tjänst/Privat) och status (Pågående).
- Mobilanpassade kort för reshistorik med datum, km, syfte och adresser.
### Changed
- **Breaking:** All inline-styling ersatt med CSS-klasser. Alla 6 frontend-sidor omskrivna.
- Formulär använder nu konsekvent `.field`/`.form-grid`-mönster med labels ovanför inputs.
- Login-sidan centrerad med kortlayout.
- Inställningar grupperade i separata kort (Home Assistant / Force Update).
- Touch-targets minst 44px höjd (Apple Human Interface Guidelines).
### Fixed
- Decimalinmatning på mobil (komma som decimaltecken gav NaN) — `DecimalInput`-komponent.

## [1.5.0] - 2025-10-22
### Added
- Förbättrad PDF-rapport: månadssummor per månad och totalsumma.
### Changed
- **Breaking:** PDF-export kräver nu ett år (`/exports/journal.pdf?year=YYYY`).
### Fixed
- Radbrytningar i PDF som kunde dela upp resor mitt i en tabellrad.

## [1.4.0] - 2025-10-15
### Added
- Home Assistant: `/integrations/home-assistant/force-update-and-poll`.
- Endpoints: `/trips/start` och `/trips/finish` med auto-beräkning av distans.
- Förbättrat PAT-/auth-flöde.
### Improved
- Route-skydd, rate limiting, structured logging.

## [1.3.0] - 2025-10-01
- Se `RELEASE_NOTES_v1.3.0.md` i repot.

## [1.0.0] - 2025-09-xx
- Första officiella release.
