# Sprint issue-23: README stämmer med API:t

Kan mergas utan granskning: ja, bara dokument, tester och testberoenden; verifieringen grön, ingen hög risk, inget körbeteende ändrat.

## Antaganden att verifiera
- Ingen privat rutin använder `scripts/populate_trips.sh`, Postman-samlingen eller `IMPROVEMENTS.md` (alla borttagna, finns i git).
- Har du kopierat det gamla HA-exemplet byter du till det nya: det gamla hade fel fält, `!secret` inne i strängar och `kj_force_update` utan kropp.
- HA-exemplet är provat i en engångs-HA 2026.12.2 mot ett test-API, inte i din Home Assistant.

## Byggt
**Ticket 01, klar.**
- README: vägar, parametrar, svar, exempel, HA-avsnittet, installation och felsökning rättade mot koden.
- Borttaget: `IMPROVEMENTS.md`, `scripts/populate_trips.sh` och Postman-samlingen (samma fel fält som README; inte nämnd i issuet).
- Nytt test `api/tests/test_readme.py` kör README:s exempel mot API:t, så att de inte glider isär igen. `jinja2` och `PyYAML` i `requirements-dev.txt`.
- `Makefile` är orörd med flit: rätt port skulle låta `make purge-trips` nå ett riktigt API och radera utan bekräftelse.

Ett åtgärdsvarv: ett nytt CORS-råd pekade på `PUBLIC_ORIGIN`, som också styr nginx-grinden. Rättat och omgranskat.

## Verifiering
- Hela sviten: 166 passed, 3 xfailed (d79aac9). Därefter en ändrad README-mening; `test_readme.py` 13 passed (30aaa6e).
- `ci-smoke.sh` och webbygget: gröna (50b4fd8; ingen kod har ändrats sedan dess utöver `test_readme.py`).

Dokument: README.md, CHANGELOG.md.

## PR #28 (issue 18)
Ändrar också README och CHANGELOG. Provmerge av hela branchen: inga konflikter. Raden om HA i felsökningen står kvar i backloggen tills #28 är mergad.

## Förslag att granska
Inga. Uppdraget var självt ett lågt förslag, och inget högt hittades.

## Nytt i backloggen
6 rader i [`docs/backlog/issue-23.md`](../../docs/backlog/issue-23.md). Inga borttagna. Viktigast att veta: `delete_all_trips.sh` säger "Deleted" även när raderingen nekas.

## Så justerar du
Ändra `.scratch/issue-23/` eller `.team/issue-23/`, eller skriv i `.team/issue-23/feedback.md`, och kör `/ai-team:sprint issue-23`.
