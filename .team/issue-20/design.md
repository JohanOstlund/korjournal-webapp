# Design issue-20

Reglerna läggs i indatamodellerna som gemensamma typer, och en gemensam felhanterare gör valideringsfel till ett säkert 422. Ingen databasändring, inget nytt beroende, ingen ändring i webben.

**Kört** = mätt 2026-12-29 mot engångs-MariaDB 11 med `spikes/test_spike_varden.py`, på dagens kod och på en provisorisk lösning. Resten är läst i koden.

## 1. Nuläge

Alla issuets exempel stämmer (**kört**, 500 om inget annat står):

| Värde | Var i `api/app/main.py` |
|---|---|
| `nan`, `inf` i mätarställning, sträcka och mallens sträcka, även som sträng (`"nan"`) | `TripIn`, `StartTripIn`, `FinishTripIn`, `TemplateIn` (407-466). `-inf` som sträcka ger redan 400 |
| År 1 med tidszon öster om UTC, och år 9999 med zon väster om UTC | `to_naive_utc` (373-377), `OverflowError` i valideringen |
| `year` -1, 9999, 10000 (CSV och PDF); `year=0` bara i PDF. CSV tolkar 0 som alla år | `swedish_year_start` (391-397), 1167, 1212 |
| `expires_days` 3 000 000 | `create_token` (339) |
| Tokennamn 101 tecken | `CreateTokenIn` (317-320), kolumn `String(100)` |
| HA-token med å, ä, ö: sparas med 200, sedan 500 vid varje hämtning | `put_settings` (697-698), `ha_poll` (731), `ha_force_update_and_poll` (760) |
| Negativt HA-värde ger 200 | `ha_poll` (738) |

**Samma fel, inte nämnt i issuet (kört):**
- För lång text i alla fält med fast kolumnbredd: `scope`, `vehicle_reg`, `driver_name`, mallens namn, förare och regnr, användarnamn, HA-fälten. Fritext på 70 000 tecken, och text med ogiltiga Unicode-tecken.
- Start -1e308 och slut 1e308: skillnaden blir oändlig.
- Lösenord över 72 byte när en användare skapas (gränsen i `bcrypt` 5). Byte av lösenord går genom samma funktion.
- `wait_seconds` som inte ryms i ett flyttal.

**Ger inte 500 (kört):** orimliga id:n (404), trasig HA-adress (502), `nan` i `force_data_json`.

**Fällan:** en gräns i modellen räcker inte. FastAPI:s vanliga 422 ekar värdet i `input`, och `nan` går inte att skriva som JSON, så felsvaret blir i sig 500. Detsamma gäller ogiltiga Unicode-tecken.

## 2. Beslut

### D1. Felhanterare
En hanterare för `RequestValidationError` bredvid den för `RateLimitExceeded` (152). Den svarar 422 med samma form som i dag, `{"detail": [{type, loc, msg}]}`, men utan `input`, `ctx` och `url`. Då ekas inte heller inklistrade hemligheter.

### D2. Gemensamma typer, ovanför `TripIn`
- `Km`: `ge=0, le=MAX_KM, allow_inf_nan=False`. För mätarställningar och mallens sträcka.
- `TripKm`: som `Km` men utan `ge=0`. För resans sträcka, så att en negativ sträcka fortsatt ger 400 från `validate_trip`.
- `MAX_KM = 10_000_000` (PO).
- `UtcDateTime`: en omslutande funktion gör `OverflowError` till `ValueError`. `to_naive_utc` själv ändras inte: `swedish_year_start` fångar dess `OverflowError`.
- `FreeText`: högst 10 000 tecken, för alla `Text`-kolumner. MariaDB rymmer 65 535 byte, alltså 16 383 tecken i värsta fall. För `force_data_json` kontrolleras den serialiserade längden i `put_settings`, 400.
- **Ensamt surrogattecken:** ingen indatamodell har kvar en ren `str`. Pydantic släpper igenom tecknet i `str` men nekar det (`string_unicode`, 422) så snart fältet har `max_length` (**kört**). Därför får även `LoginIn`, `ChangePasswordIn`, `CreateUserIn` och `HAPollIn` en längd: kolumnens, annars `FreeText`. Lösenordens 72 byte kontrolleras efter det.
- **NUL-tecken** nekas av samma strängtyp (`input_text`), 422. PostgreSQL kan inte spara dem.
- **`force_data_json`** är en `dict` och täcks inte av typerna. Ett surrogat där sparas i dag och gör att `GET /settings` ger 500 därefter (**kört**). `put_settings` provar `json.dumps(..., ensure_ascii=False).encode()` före sparandet; `UnicodeEncodeError` ger 400. Hör till ticket 3. En för djupt nästlad `dict` nekas också med 400, eftersom `GET /settings` inte kan lämna ut den. Texten sparas oescapad (`ensure_ascii=False`), så att gränsen på 10 000 tecken ryms i `TEXT`. Läsning av äldre värden och anropet till HA påverkas inte, eftersom båda går via `json.loads`.
- Fält med fast bredd: `Field(max_length=APIToken.name.type.length)` och så vidare. Längden hämtas ur `models.py` och kan inte glida isär från kolumnen.

### D3. Övriga gränser
- `year`: `Query(None, ge=1, le=9998)` i CSV och PDF. `year=0` i CSV ger alltså 422 i stället för alla år.
- `expires_days`: `le=36500`.
- `wait_seconds`: `Query(35, ge=0, le=120)`.
- Lösenord (PO, ticket 2): högst 72 byte i UTF-8, 400 på svenska bredvid kontrollen av minst 8 tecken, i `create_user` och `change_password`.

### D4. Home Assistant
- En funktion `ensure_ha_token_usable(token)`: `isascii()` och `isprintable()`, annars 400 på svenska. Den anropas i `put_settings` före sparandet, och i `ha_poll` och `ha_force_update_and_poll` innan huvudet byggs. Det senare täcker redan sparade token och `HA_TOKEN` ur miljön. Felet ekar aldrig token.
- `ha_poll`: `if not 0 <= value_km <= MAX_KM` före avrundningen, så att -0,04 nekas och `nan` faller i samma villkor. Svar 502, "Home Assistant gav ingen rimlig mätarställning".

### D5. Statuskoder
422 för regler i modellen, 400 för regler i koden. Befintliga 400 ligger kvar. Webben ändras inte: i dag visar den svarstexten som den är, och `felText` i PR #31 läser antingen en text eller en lista med `loc` och `msg`. Därför ska D1 behålla den formen.

### D6. Redan sparade värden
Läsning och export rörs inte: utdatamodellerna får inga gränser. Att spara om en resa eller mall med ett orimligt värde kräver att värdet rättas, som för resor med slut före start.

**Provat:** med D1-D4, utom längderna i avsnitt 1, lösenordet och `wait_seconds`, gav inget av issuets exempel 500. Repots befintliga svit mot samma lösning: 223 gröna, ingen röd (6 min 35 s på en belastad dator).

## 3. Bortvalt
- **Kontroller med `HTTPException(400)` i varje väg.** Svenska texter, men samma regel på fem ställen och lätt att glömma nästa fält.
- **Fånga databasens `DataError` centralt.** En regel för alla längder, men SQLite ger inget fel och svaret kan inte säga vilket fält.
- **Översätta Pydantics feltexter.** Fältnamnet och gränsen framgår; kan göras i D1:s hanterare om någon vill.

## 4. Sömmar
Inga nya. HTTP mot riktig API-process och MariaDB, och låtsas-HA:t `api/tests/fake_ha.py`. Tester läggs i befintliga `test_resor.py`, `test_export.py`, `test_behorighet.py` och `test_home_assistant.py`.
- `httpx` skickar `nan` i `json=`; stora tal skickas som text i `content=`.
- Redan sparad HA-token med å: skriv den direkt i testdatabasen eller starta API:t med `HA_TOKEN`.
- Ett avvisat anrop ska inte ha sparat något.

**Långa lösenord från förr (PO: tas med i ticket 2):** ett konto med lösenord över 72 byte som skapats med `bcrypt` 4 (som kortade av tyst) kan inte logga in när imagen byggs med `bcrypt` 5 (**kört** med 4.3.0 och 5.1.0). `requirements.txt` låser inte versionen. `verify_password` jämför därför de första 72 byten.

## 5. Uppdelning (förslag, tre tickets)
1. **Resor och mallar:** D1, D2.
2. **Export, API-token och konton:** `year`, `expires_days`, längder, lösenord. Blockeras av 1.
3. **Home Assistant:** D4, `wait_seconds`, HA-fältens längder. Blockeras av 1.

Dokument: README (resor, API-token, export, HA) och CHANGELOG under `Unreleased`. Utrullning: ny API-image, inget att uppgradera i databasen.

## 6. #21
Tas inte med (PO). Mätt som underlag: `splitInRow=1` på `LongTable` ger 200 för 6000 tecken (5 sidor), och DejaVu Sans visar "Łódź" men inte emoji. Det kräver en ny typsnittsfil i imagen. `FreeText` på 10 000 tecken stänger inte ute #21:s fall med 6000.

## 7. Backloggen
| Fynd | Vad som händer |
|---|---|
| issue-17: orimligt stora km-värden går att spara | Åtgärdas i ticket 1, raden tas bort |
| issue-23: felsökningen för HA nämner bara `HA_TOKEN` | Rättas i ticket 3, samma avsnitt i README. Raden tas bort |
| issue-17: `ci-smoke.sh` pratar med den som redan lyssnar | Orörd. Kör med ledig `PORT` |
| issue-18: summan på de 500 senaste resorna (`list_trips`) | Orörd, inte indata |
| issue-15: resa kortare än en minut (webben) | Orörd, webben ändras inte |
| issue-23: Makefilen, `delete_all_trips.sh`, exemplet `kj_create_trip` | Orörda |

## 8. Verifiering
`ci.yml` har inga `paths`-filter, så båda jobben gäller även dokumentändringar.
- **api**, i `api/`: `pip install -r requirements-dev.txt`, `../scripts/ci-smoke.sh`, `python -m pytest` (Python 3.12, MariaDB 11, miljön ur `ci.yml`).
- **api lokalt**, i roten: `NAMN=korjournal-issue20-svit PYTHON=<venv>/bin/python scripts/test-api.sh`. Behåll `TIDSGRANS` på 600: sviten tog 6 min 35 s på en belastad dator.
- **web**, i `web/`: `npm ci`, `NEXT_PUBLIC_API_URL=/api npm run build` (Node 20).
- `docker-publish.yml` körs bara på taggar och gäller inte sprinten.
