# Backlogg från sprint issue-17

## Drift

- **Röktestet i `/deploy` läser `ADMIN_*` ur `.env` utan att hantera citattecken eller mellanslag** (`.claude/commands/deploy.md`, steg 4). Den som har ett sådant lösenord får en nekad inloggning i röktestet. Fanns före sprinten. Åtgärd: läs värdena med samma `E()` som i steg 2. läst i koden
- `medel` **SQLite med bara `docker-compose.yml` saknar namngiven volym** (`docker-compose.yml`, tjänsten `api`). Den som kör så får en tom journal efter `docker compose down`, och uppgraderingen kräver ett eget kommando. README säger det. Åtgärd: lägg till en namngiven volym, beskriv hur en befintlig databas flyttas dit och ta bort undantaget under Uppgradera. kört

## Skript

- **`ci-smoke.sh` pratar med den server som redan lyssnar på porten** (`scripts/ci-smoke.sh`, `PORT`). Den som kör skriptet på en dator där API:t redan går på 8080 provar det API:t i stället, med skriptets inloggning. Åtgärd: avbryt om porten är upptagen. kört

## Indata

- **Orimligt stora km-värden går nu att spara** (`api/app/main.py`, resornas och mallarnas indatamodeller). Bara direkta API-anrop: 1e308 ryms i `DOUBLE`, och en summa av sådana blir oändlig. Åtgärd: en övre gräns, tillsammans med issue #20. läst i koden
