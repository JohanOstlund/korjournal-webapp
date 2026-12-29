# Dialog issue-23

## PO, grillning runda 1 (2026-12-29)
- Endast dokumentation och exempel. Stämmer text och API inte överens rättas texten, inte API:t.
- `IMPROVEMENTS.md` och `scripts/populate_trips.sh` tas bort (inget i repot använder dem, git har historiken).
- README: allt fel om API:t rättas, inklusive HA-exemplet; ingen ny fullständig API-referens. Versionslistan överst ersätts av en länk till CHANGELOG. Språk: svenska.
- Utanför: `make migrate` (#17), Makefile och `scripts/delete_all_trips.sh` (ändra inte förvald port: då börjar `make purge-trips` nå API:t och radera), Postman-samlingen. Fel där blir backloggrader.
