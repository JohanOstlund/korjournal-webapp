# Migrationer

Migrationerna följer med i API-imagen. Att uppgradera en databas i drift beskrivs under
[Uppgradera](../../README.md#uppgradera): hämta image, säkerhetskopia, stoppa API:t,
`alembic upgrade head` i en engångscontainer, starta.

`env.py` läser `DATABASE_URL` och skriver ut vilken databastyp och databas det arbetar mot.

## Ny schemaändring

1. Ändra modellen i `app/models.py`.
2. Skriv en migration i `alembic/versions/`, med den förra som `down_revision`.
3. Migrationen ska kontrollera schemat och hoppa över det som redan finns, även en tabell som
   saknas. API:t skapar saknade tabeller vid start, så en databas kan redan ha ändringen utan att
   vara versionsmärkt (se `docs/adr/0001`).
4. Lägg till utgångsläget i `tests/test_migrationer.py` och kör sviten (`scripts/test-api.sh`
   från repots rot).

`alembic revision --autogenerate -m "beskrivning"`, körd från `api/` i ett utcheckat repo med
`DATABASE_URL` mot en utvecklingsdatabas, ger ett utkast. Granska det: det saknar kontrollerna i
steg 3, och ett byte av namn kan se ut som en borttagen och en ny kolumn.

Ändra aldrig en migration som redan har släppts, annat än för att den ska tåla fler utgångslägen.
