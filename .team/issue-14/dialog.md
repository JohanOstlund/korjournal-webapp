# Dialog issue-14

## po, grillning runda 1

Avgjort (vad/varför):
- Utfallet: en PR mot API:t ska kunna mergas på grön CI utan att någon provar för hand.
- Ryms i en sprint med fem tickets: (1) skelett (pytest, MariaDB, CI, README) med resor, (2) behörighet och API-token, (3) export, (4) Home Assistant, (5) migrationer. Prioritet i den ordningen.
- Ett test skriver aldrig fast ett fel som väntat beteende. Små rättningar görs här, med rad i CHANGELOG; övriga blir issue-förslag och strikt xfail.
- "Testerna fallerar" bevisas genom att tillfälligt bryta en regel per punkt och notera det röda testet i ticketen. Inget mutationsverktyg.

## architect, grillning runda 1

- Svar på Q7 (tester): riktig uvicorn-process i stället för `TestClient`. Då behövs inget internt grepp för inloggningsgränsen, och miljön ärvs inte. Skäl i `design.md`.
- Svar på Q8 (tester): ja, `main_old.py` och `routes/auth.py` lämnas till #11.
- Jämförelsen i punkt 5 görs i `information_schema` mot en databas som API:t skapat från tomt, inte med `compare_metadata`: då importeras inga modeller.
- P2 (FLOAT): rekommenderar eget issue med strikt xfail, inte rättning här, eftersom det kräver ALTER mot driften.

## po, grillning runda 2

Fronten är tom. Spec och fem tickets skrivna.

Beslutsträdet, avgjort:
- Rätta token-500 och alembics miljöfil här: ja.
- Avrundade mätarställningar: eget förslag och strikt xfail, inte migration 003. Kolumnändring i drift är inte en liten rättning, och bara decimaler från 100 000 km berörs. Valde bort testarens rekommendation; allvaret ska framgå av förslaget.
- Ogiltiga värden: 400 i create, update och finish. Jag har läst webben: finish-fel visas för användaren, det finns ett fält för slutmätarställning och en pågående resa kan redigeras, så ingen resa blir omöjlig att avsluta. Ändrar mitt beslut från runda 1.
- Tidszon: räkna om till UTC. Svensk tid i export: förslag och strikt xfail.
- Radera användare med data: 409 utan kaskad. Hur ett konto ska kunna avslutas är människans beslut.
- HA-fel: 504 vid tidsgräns, 502 annars, klartext. Webben loggar inte ut på 401, men ett 401 från HA ska ändå inte bli API:ts.
- CSV: ingen summarad.
- README: alembic-raden i ticket 05; `make migrate` blir förslag.

Till förslagen vid sprintens slut: avrundningen, svensk tid i export, övriga fel i README och `make migrate`, PDF utan år använder processens startår, webben avslutar en resa utan slutvärde när HA-anropet misslyckas.

## po, efter testarens och utvecklarens granskning

- Infört: avrundningen får inte göra en resa omöjlig att avsluta; decimalpunkt i export; extra API-process i fixturen; neutral rad om tillägg i 02-04.
- Ja till: `raises=AssertionError` på strikta xfail, avslut av annans resa via regnr ger 404, `nan` och 200 utan JSON ger 502.
- CHANGELOG: varje ticket skriver sin egen rad och 05 blockeras bara av 01. Krocken med PR #16 löses en gång oavsett.

## po, demo ticket 01

- Godkänd och `klar`. CI på GitHub bekräftas i PR:en.
- Svar till utvecklaren: ja, `PUT` med bara ett mätarvärde och utan `distance_km` tömmer sträckan. Den går inte att räkna, och en gammal sträcka skulle inte stämma med mätaren.
- Till backloggen vid sprintens slut: R1-R3 i `risks.md`; förslaget om avrundningen ska säga att marginalen saknas i `PUT` och att `float_slack` tas bort när kolumnen blir DOUBLE; README:s HA-exempel `kj_create_trip` skickar fält som API:t inte har.

## po, granskningen av ticket 02

- (a) Ja: återkallade tokens och sparad HA-inställning räknas som data och hindrar radering, enligt specen. README förtydligas (utvecklaren).
- Till backloggen: hur ett konto avslutas; gränser för tokennamn och för stora `expires_days` (500 i dag); adminsidan visar rå JSON i stället för `detail`.

## po, granskningen av ticket 03

- 0 visas som tom ruta i PDF: rättas nu i ticket 03. Samma fel som i CSV, och några rader. Specen förtydligad.
- Till backloggen: mycket lång fritext fäller hela årets PDF-export; fritexten har ingen längdgräns.

## po, demo ticket 03

- Godkänd och `klar`.
- Till backloggen: R5 (mycket långt syfte eller adress ger 500 för hela årets PDF, medel; samma sak som förra raden om lång fritext); R6 (tecken utanför PDF-typsnittet); R7 slås ihop med R1 och R4; README anger fel vägar för HA-inställningarna (ihop med övriga README-fel).

## po, demo ticket 04

- Godkänd och `klar`.
- Till backloggen: egen HA-adress går inte att tömma i webben; R8 (HA-token med å, ä, ö ger 500 och negativt HA-värde godtas) slås ihop med R1.
