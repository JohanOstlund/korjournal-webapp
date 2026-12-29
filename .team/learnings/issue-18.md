# Lärdomar issue-18

- Ett kriterium om "inga nya 500" ska pröva båda ändarna av värdemängden (även sparade data), inte bara parametern i issuet: kalenderns andra ände kostade ett extra varv.
- Ett STOPP för ett fel sprinten själv infört rättas direkt om det är några rader; att först diskutera om det kan accepteras gav inaktuella dokument och dubbel verifiering.
- Förvalda värden ur klockan bevisas med en fast klocka i API-processen (`api/tests/klocka/sitecustomize.py`); `/openapi.json` räcker inte.
- Tester av lokal tid sätter `TZ=UTC` för API-processen, annars kan fel kod bli grön på en svensk dator.
- Städraden efter en container med `--rm` får inte fälla skriptet (`docker stop ... || true`).
