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
