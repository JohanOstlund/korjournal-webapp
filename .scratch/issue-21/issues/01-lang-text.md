# 01: PDF:en går att hämta även med mycket lång text

**What to build:** Årets PDF hämtas och innehåller all sparad text även när en resa inte ryms på en sida. Den resan fortsätter på nästa sida; alla andra resor hålls hela, som i dag. Se specens "Lång text".

**Blocked by:** None (can start immediately)

**Status:** klar

- [x] 10 000 tecken (numrerade ord) i syfte, startadress och slutadress: 200 inom 30 s, varje ord finns.
- [x] Syfte på 6000 tecken: 200.
- [x] En lång resa mellan två korta: alla tre finns med, månadssumma och totalsumma räknar var och en en gång.
- [x] Lång resa först i sin månad, eller i en månad som börjar långt ned på en sida: 200, ingen text saknas.
- [x] Många resor som var och en ryms på en sida, även en först i sin månad längst ned och resorna efter en lång resa: ingen delas. Provet går rött om alla rader tillåts delas.
- [x] Befintliga exportprov gröna.
- [x] CHANGELOG: en rad under Unreleased / Fixed.

Dokument: CHANGELOG (`Fixed`). README och agentinstruktionerna: inget behövdes, de säger bara att PDF-export finns, inget om textlängd eller sidbrytning.

## Verifiering (utvecklare)

Samma träd som committen med rättningen: `scripts/test-api.sh` 237 gröna (varav `test_export_pdf.py` 14 av 14, före rättningen 10 röda och 4 gröna), `ci-smoke.sh` OK på ledig port mot MariaDB 11. Python 3.13 lokalt. Web-jobbet inte kört: inget i `web/` ändrat.

## Acceptanstester (testare)

Commit 8f4a33a, `api/tests/test_export_pdf.py`.

`PYTHON=<venv>/bin/python scripts/test-api.sh tests/test_export_pdf.py`

- Nu: **10 röda, 4 gröna** (17 s). De röda får 500 för den långa raden. De gröna är vakterna "vanliga resor delas inte".
- Tillfällig kopia med rakt `splitInRow=1`: 4 röda (just vakterna), 10 gröna.
- Tillfällig kopia med designens underklass: 14 gröna, befintliga exportprov likaså (43 av 43 med en tidigare, snävare version av längdsvepet).
- CHANGELOG-raden prövas inte av testerna.
- pypdf finns redan i `requirements-dev.txt`; inget nytt beroende.

## Testvarv på 2c1c3b4 (testare): inte klar

**STOPP (granskarens fynd, bekräftat):** vanliga resor efter en lång resa i samma månad delas. Delarna ärver `splitInRow=1`. Rött test `test_vanliga_resor_efter_en_lang_resa_delas_inte` i commit 0110506. `sidor()` tar nu bara bort sidans eget nummer.

Verifiering (api-jobbet):
- `scripts/test-api.sh`: 237 gröna på 2c1c3b4 (253 s, Python 3.13).
- `scripts/ci-smoke.sh`: OK (ledig port, MariaDB 11).
- `test_export_pdf.py` + `test_export.py` i byggd image (Python 3.12, commit 0110506): 43 gröna, 1 röd (den väntade).
- Web-jobbet inte kört: `web/` oförändrad.

Kriterier: 10 000 x 3, 6000, lång mellan korta (summor), lång först i månaden (5 lägen), längdsvep runt sidhöjden, befintliga exportprov och CHANGELOG-raden är belagda. "Ingen delas" är inte uppfyllt.

Utforskat:
- `prov/radbryt.py api 120` (slumpade journaler, 4 min): bygget 93 journaler, 0 undantag, 0 tappade eller dubbla ord, **79 med delad vanlig resa**. Med provisorisk rättning (`part.splitInRow = 0` på delarna, tillfällig kopia): 57 journaler, 0 / 0 / 0, och 44 av 44 gröna i de två testfilerna.
- 100 resor à 10 000 tecken: 821 sidor, 14 s.
- Byggd image mot MariaDB, riktiga anrop: ett ord på 10 000 `W`, 10 000 radbrytningar, markup, förare 190 + regnr 32 och 65 000 tecken i syftet gav alla 200 med slutordet kvar (som mest 4,9 s); CSV 200. Tre samtidiga exporter med 65 000 tecken 20 s, `/health` svarade 200 på 0,45 s under tiden. Inga spårutskrifter i loggen.

## Rättning av STOPP (utvecklare)

Delarna av en delad rad får `splitInRow = 0`, så resorna efter den långa hålls hela. Kört på samma träd som rättningens commit (Python 3.13):
- `scripts/test-api.sh`: 238 gröna.
- `scripts/ci-smoke.sh`: OK (ledig port, MariaDB 11).
- `.team/issue-21/prov/radbryt.py`: 38 journaler (avbrutet av tidsbudgeten, lasten på datorn var cirka 17), 0 undantag, 0 tappade eller dubbla ord, 0 delade vanliga resor. 100 resor à 10 000 tecken: 826 sidor, 34 s (2c1c3b4 mätt direkt efteråt under samma last: 31,5 s mot 30,4 s efter rättningen).

## Godkänd (PO)

Godkänd på `26c6ce8`: alla kriterier är belagda av `test_export_pdf.py`, inklusive det röda testet från `0110506`, och sviten (238 gröna) och `ci-smoke.sh` går igenom. Granskare och arkitekt utan fynd. CHANGELOG-raden stämmer med det föraren märker. Testarens bekräftelse på `26c6ce8` pågick när detta skrevs; ett STOPP därifrån öppnar ticketen igen.

## Omprov på 26c6ce8 (testare): klar

- `scripts/test-api.sh`: 238 gröna (262 s, Python 3.13), inklusive `test_vanliga_resor_efter_en_lang_resa_delas_inte`.
- `prov/radbryt.py api 120`: 47 journaler inom tidsbudgeten, 0 undantag, 0 tappade eller dubbla ord, 0 delade vanliga resor.

Backlogg: rad om extremt mycket gammal fritext i docs/backlog/issue-21.md.
