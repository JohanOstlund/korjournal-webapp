# 01: PDF:en går att hämta även med mycket lång text

**What to build:** Årets PDF hämtas och innehåller all sparad text även när en resa inte ryms på en sida. Den resan fortsätter på nästa sida; alla andra resor hålls hela, som i dag. Se specens "Lång text".

**Blocked by:** None (can start immediately)

**Status:** öppen

- [ ] 10 000 tecken (numrerade ord) i syfte, startadress och slutadress: 200 inom 30 s, varje ord finns.
- [ ] Syfte på 6000 tecken: 200.
- [ ] En lång resa mellan två korta: alla tre finns med, månadssumma och totalsumma räknar var och en en gång.
- [ ] Lång resa först i sin månad, eller i en månad som börjar långt ned på en sida: 200, ingen text saknas.
- [ ] Många resor som var och en ryms på en sida, även en först i sin månad längst ned: ingen delas. Provet går rött om alla rader tillåts delas.
- [ ] Befintliga exportprov gröna.
- [ ] CHANGELOG: en rad under Unreleased / Fixed.

## Acceptanstester (testare)

Commit 8f4a33a, `api/tests/test_export_pdf.py`.

`PYTHON=<venv>/bin/python scripts/test-api.sh tests/test_export_pdf.py`

- Nu: **10 röda, 4 gröna** (17 s). De röda får 500 för den långa raden. De gröna är vakterna "vanliga resor delas inte".
- Tillfällig kopia med rakt `splitInRow=1`: 4 röda (just vakterna), 10 gröna.
- Tillfällig kopia med designens underklass: 14 gröna, befintliga exportprov likaså (43 av 43 med en tidigare, snävare version av längdsvepet).
- CHANGELOG-raden prövas inte av testerna.
- pypdf finns redan i `requirements-dev.txt`; inget nytt beroende.
