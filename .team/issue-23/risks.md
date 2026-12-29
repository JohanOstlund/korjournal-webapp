# Risker issue-23 (förfining, runda 1)

Allvar: låg (dokumentation). S = sannolikhet, K = konsekvens (L/M/H).

| # | Risk | S | K | Hantering |
|---|---|---|---|---|
| R1 | "Går att anropa" bevisas med statuskod. API:t ignorerar tyst okända fält och frågeparametrar, så fel namn ger 200 utan effekt (`GET /trips?limit=` är ett sådant fall). | H | M | Test: namnen jämförs mot `/openapi.json`; anrop som skriver läses tillbaka och värdena jämförs. |
| R2 | README glider isär från API:t igen efter sprinten. | H | L | Litet bestående test (F1). |
| R3 | HA-exemplet går igenom mot API:t men fungerar inte i HA: `!secret` kan bara vara ett helt YAML-värde, inte en del av en sträng (rest_command `url` och `Authorization`). Jinja-mallen kan ge ogiltig JSON. | H | M | Design + engångsprov (F3). HA:s egen tolkning provas inte. |
| R4 | Ett prov eller en läsare kör exempel mot driften: `BASE=http://localhost:8080` är driftens port på den här maskinen. | M | H | Prov sätter alltid egen `BASE` mot engångs-API med engångsdatabas och avbryter om porten är 8080 eller 8000. |
| R5 | En "rättad" förvald port (8000 till 8080) i `delete_all_trips.sh`/`Makefile` gör att `make purge-trips` utan argument når driften. Skriptet raderar utan bekräftelse. | M | H | Design: rör inte skriptet eller Makefilens förval i den här sprinten (F4). |
| R6 | `populate_trips.sh` rättas och får port 8080: påhittade resor hamnar i den riktiga körjournalen. | M | M | Ta bort skriptet (F5). |
| R7 | Riktig token, adress, IP, regnr eller enhets-id följer med in i exempel eller provloggar i ett publikt repo. | L | H | Kontroll: läs diffen; bara platshållare (`<...>`), inget från `.env`. |
| R8 | `IMPROVEMENTS.md` ger skadliga råd till den som följer den, t.ex. `alembic revision --autogenerate` mot en databas i drift och 24 h sessionstid. | L | M | Ta bort filen (F6). |
| R9 | Exempel provas bara med inloggnings-JWT, men automationer använder API-token. | L | L | Engångsprovet kör HA-anropen med API-token. |

## Vad som finns i dag
`test_behorighet.py::test_alla_vagar_ar_antingen_provade_eller_uttalat_oppna` håller listan över vägar mot `/openapi.json`, men inget test läser README, HA-exemplet eller skripten.

## Sett vid sidan av (utanför issuet, lågt)
- `delete_all_trips.sh` skickar `?limit=1000` som inte finns; API:t ger högst 500, så "alla" raderas inte.
- `postman/Korjournal.postman_collection.json` har samma gamla fältnamn som `kj_create_trip`.

## Frågor
- **F1 (PO/testare): bestående test eller engångsprov?** Rek.: båda, smalt. Bestående `api/tests/test_readme.py`: varje `METOD /väg` och frågeparameter i README finns i `/openapi.json`, och varje JSON-kropp i README har bara kända fält och alla obligatoriska. Resten (curl-block, svarsexempel, felkoder, HA-YAML) provas en gång i `prov/`.
- **F2 (PO): vad täcker kriteriet?** Rek.: Given ett engångs-API, When varje anrop i README körs med platshållarna ifyllda, Then 2xx, skickade värden går att läsa tillbaka och visade svarsfält finns i svaret. Vägar som kräver HA provas mot `fake_ha.py`. Docker-, nginx- och installationskommandon ingår inte. Omvänt krav (alla vägar ska stå i README) ställs inte.
- **F3 (arkitekt): HA-exemplets form?** Rek.: `secrets.yaml` har hela URL:erna och hela headern `Bearer <PAT>`, `!secret` står ensamt. Provet renderar payload-mallen med Jinja och stubbad `now()` och postar resultatet. Att HA tolkar YAML:en så är ett antagande enligt HA:s dokumentation.
- **F4 (PO): ska förvald port i `delete_all_trips.sh` och `Makefile` rättas?** Rek.: nej, utanför issuet; en rad i `docs/backlog/issue-23.md` med R5 som villkor.
- **F5 (PO): rätta eller ta bort `populate_trips.sh`?** Rek.: ta bort; inget i repot anropar det.
- **F6 (PO): uppdatera eller ta bort `IMPROVEMENTS.md`?** Rek.: ta bort; CHANGELOG och git bär historiken.

## Läge efter ticket 01 (50b4fd8)
- R1, R2: täckta av `api/tests/test_readme.py`.
- R3: provad i Home Assistant 2026.12.2 (`prov/ha_prov.py`), inte längre bara ett antagande.
- R4, R7, R8, R9: täckta (testet vägrar annan adress; diffen har bara platshållare; filen borttagen; HA-anropen går med API-token).
- R5, R6: skriptets port orörd; `populate_trips.sh` borttaget.
- Ny: CORS-rådet i README pekar på `PUBLIC_ORIGIN` (ticket 01, Fynd 1).
