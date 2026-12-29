# Dialog issue-23

## PO, grillning runda 1 (2026-12-29)
- Endast dokumentation och exempel. Stämmer text och API inte överens rättas texten, inte API:t.
- `IMPROVEMENTS.md` och `scripts/populate_trips.sh` tas bort (inget i repot använder dem, git har historiken).
- README: allt fel om API:t rättas, inklusive HA-exemplet; ingen ny fullständig API-referens. Versionslistan överst ersätts av en länk till CHANGELOG. Språk: svenska.
- Utanför: `make migrate` (#17), Makefile och `scripts/delete_all_trips.sh` (ändra inte förvald port: då börjar `make purge-trips` nå API:t och radera), Postman-samlingen. Fel där blir backloggrader.

## PO, grillning runda 2 (2026-12-29)
1. Bestående `api/tests/test_readme.py`: ja, i arkitektens omfattning (vägar och parametrar, curl-block, svarsexempel, HA-exempel; rött om inget hittas), `jinja2` och `PyYAML` i `requirements-dev.txt`. Resten engångskontroll. Testaren äger vad som räknas som bevis.
2. Makefile: orörd, backloggrad. Valde bort arkitektens rättning: issuet och README handlar inte om Makefile. Ett portbyte bara i Makefile når inte skriptet (`BASE` exporteras inte, kört med `make -f -`), så risken gäller skriptets egen förvalda port. Den ändras inte förrän radering kräver bekräftelse.
3. Postman-samlingen: tas bort. Ändrar runda 1 (backlogg): den är genomgående fel, README länkar inte dit och API:ts `/openapi.json` visar gränssnittet.
4. HA-exemplet: alla fyra felen ingår (`!secret` ensamt med hela värden, `payload: "{}"` med `Content-Type`, `timeout: 180`).
5. PR #28: rör inte exporttabellen, felsökningsraderna om HA-integration och "PDF kräver year", eller `conftest.py` medan den är öppen. "PDF kräver year" är undantagen från kriterierna här. Har #28 mergats före bygget: merge av main först, och HA-raden rättas.
6. `delete_all_trips.sh`, Makefile och `api/alembic/README.md`: backlogg vid avslut.

## Avslut (facilitator)
- Retro. PO och arkitekt: CORS-rådet skrevs utan att `deploy-access.sh` lästes; att köra exemplen mot ett riktigt API hjälpte. Testare: samma CORS-fel bromsade; röda tester före bygget hjälpte.
- Mergebarhet: PO, testare och arkitekt säger ja. Releasenivå (PO): ingen.
