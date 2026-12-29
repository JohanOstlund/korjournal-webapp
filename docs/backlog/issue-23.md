# Backlogg från sprint issue-23

## Skript och Makefile

- **Makefilens mål går mot fel port** (`Makefile`, `BASE`, `export-year`, `ha-force`). Den som kör målen utan `BASE` når ingenting på 8000, API:t lyssnar på 8080; `ha-force` saknar dessutom JSON-kropp och får 422. Åtgärd: port 8080 och `-d '{}'` med `Content-Type`. kört (422), läst i koden (porten)
- **`make seed-admin` kör ett skript som inte finns** (`Makefile`, `create_admin_and_token.py`). Den som kör målet får ett fel. Åtgärd: ta bort målet; API:t skapar admin vid start. läst i koden
- **`delete_all_trips.sh` tar inte alla och rapporterar fel** (`scripts/delete_all_trips.sh`, `make purge-trips`). Port 8000, `?limit=1000` ignoreras så högst 500 tas per körning, och "Deleted trips" skrivs även när raderingen nekas. Åtgärd: ta bort skriptet, eller kräv bekräftelse innan porten rättas, så att förvalet inte börjar radera en riktig journal. läst i koden

## Dokumentation

- **Alembic-README säger att migrationerna körs i containern** (`api/alembic/README.md`). Den som uppgraderar en databas; alembic finns inte i imagen. Åtgärd: rätta tillsammans med #17. läst i koden
- **HA-exemplet `kj_create_trip` kan inte köras två gånger inom en timme för samma bil** (`README.md`, `ended_at`). Andra anropet får 400 för överlappande resa. Den som provar exemplet upprepat. Åtgärd: säg det i README, eller sätt sluttiden till nu och starten tidigare. kört
- **Felsökningen för HA nämner bara `HA_TOKEN`** (`README.md`, "HA-integration"). Den som sparat en egen token letar på fel ställe. Raden rördes inte medan PR #28 var öppen. Åtgärd: "`HA_TOKEN` eller din egen token". läst i koden
