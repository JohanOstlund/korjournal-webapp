# Schemat uppgraderas med alembic ur API-imagen, och varje migration tål en databas som redan har ändringen

API:t skapar saknade tabeller vid start (`create_all`) men ändrar aldrig befintliga, så varje schemaändring har krävt ett eget skript och databaserna saknar versionsmärkning. Migrationerna följer nu med i API-imagen, och `alembic upgrade head` i en engångscontainer är det enda sättet att uppgradera. Eftersom en databas skapad av `create_all` är omärkt men redan kan ha allt, ska varje migration kontrollera schemat och hoppa över det som finns: då går kommandot att köra på varje databas utan att någon först avgör vilken version den har.

## Alternativ

- **Ett handskrivet skript per ändring** (som det tidigare för HA-kolumnen): varje ändring skrivs två gånger, och ordningen mellan skripten finns bara i dokumenten.
- **Märka databasen med rätt version först** (`alembic stamp`): någon, eller kod som måste underhållas, ska gissa versionen. Fel gissning hoppar över en ändring.
- **Köra migrationerna när API:t startar**: inget steg att glömma, men databasen ändras då utan att någon hunnit ta en säkerhetskopia.

## Följder

- En ny kolumn läggs i `models.py` och i en migration som kontrollerar om den finns.
- Uppgraderingen körs före den nya API-versionen startas.
