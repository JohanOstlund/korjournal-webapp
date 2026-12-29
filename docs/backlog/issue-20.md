# Backlogg från sprint issue-20

## Konton och mallar

- **Samtidiga skapanden av samma användarnamn eller mallnamn ger 500** (`api/app/main.py`, `create_user`, `create_template`). Den som skickar samma anrop parallellt; ett lyckas, övriga faller på databasens unikhet. Åtgärd: fånga unikhetsfelet och svara 400 som vid en vanlig dubblett. kört

## Export

- **År före 1000 skrivs som `1-01-01` i exporten, och PDF:ens månadssumma grupperar då per dag** (`api/app/main.py`, `export_csv`; `api/app/pdf.py`, `render_journal_pdf`). Den som har en resa med ett så tidigt datum sparat, oftast en felskrivning. Åtgärd: skriv datumet med fyrsiffrigt år. kört (CSV), läst i koden (PDF)

## Uppstart och beroenden

- **Ett `ADMIN_PASSWORD` över 72 byte hindrar uppstart mot en ny databas med bcrypt 5** (`api/app/main.py`, `ensure_admin`). Den som sätter upp en ny installation med ett så långt lösenord. Åtgärd: kontrollera längden vid uppstart och logga vad som är fel. läst i koden
- **Flera beroenden är inte låsta till en version** (`api/requirements.txt`, till exempel `bcrypt`). En ombyggd image kan få en ny huvudversion som ändrar beteendet utan att koden ändrats. Åtgärd: lås versionerna. läst i koden

## Home Assistant

- **Ett `force_data_json` med ensamt surrogat som redan är sparat ger 500 på `GET /settings`** (`api/app/main.py`, `get_settings`). Den som sparat ett sådant värde före issue #20; `{}` i rutan rensar det. Åtgärd: lämna ett värde som inte går att skriva ut som tomt. kört
