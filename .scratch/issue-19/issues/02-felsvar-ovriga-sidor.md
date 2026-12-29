# 02: Felsvar i klartext på övriga sidor

**What to build:** Admin, mallar, inställningar (spara och testknapparna) och inloggning visar felsvar som text, med samma tolkning som i 01. Bara texten ändras: texten om osäkert sparande, spärrade fält och rutan vid sidbyte gäller resor och ingår inte här. Lyckade svar visas som i dag. Fel när en sida laddas ingår inte.

Dessutom: spara och ta bort under Redigera får inte vara tysta när servern inte svarar, eftersom det är utvägen webben hänvisar till.

**Blocked by:** 01

**Status:** klar

**Dokument:** CHANGELOG.md (Unreleased). README.md beskriver inte de här felsvaren.

- [x] Varje sida visar `detail` utan klamrar eller nyckelnamn.
- [x] 422-lista visas som fält och meddelande, utan det inskickade värdet.
- [x] Svar som inte är JSON visas som `HTTP <status>`, nätfel som text.
- [x] CHANGELOG.
- [x] Redigera: spara och ta bort utan svar säger att det är osäkert om det gick igenom (specen, "Redigera utan svar"). Tillagt efter bygget.

## Acceptansprov (testare)

- Commit 9b7ee3b, `.team/issue-19/prov/prov.py`. Kör: `.team/issue-19/prov/kor.sh sidor`; enskilda fall med `FALL=namn1,namn2`. `kor.sh` utan argument kör nu även `sidor`.
- Rött mot nuvarande webb: 9 fall, 9 röda (rå JSON), cirka 20 s utan bygge. Mot en tillfällig lösning (inte sparad) 9 av 9 gröna.
- Fallen: `admin_skapa`, `admin_ta_bort`, `mall_spara`, `mall_ta_bort`, `installningar_spara`, `testa_poll`, `testa_force`, `inloggning`, `lista_422`. Varje ställe prövas med `detail`, svar som inte är JSON (`HTTP 502`) och nätfel (texten ska nämna att servern inte gick att nå). Lyckad poll ska visas som förut.
- Sidornas laddfel (`GET /... 500`) ingår inte: ticketen nämner spara, ta bort, testknapparna och inloggningen. CHANGELOG provas inte.
- Resultat (utvecklare): commit 0b8550b, `.team/issue-19/prov/kor.sh` 40 av 40 gröna (varav `sidor` 9), 78 s utan bygge. Web-bygget i board.md gick igenom. api är orört.

- Redigera utan svar (utvecklare): commit 7315ce7, hela provet 42 av 42 gröna (varav `sidor` 11), 81 s utan bygge. Web-bygget gick igenom.

## Test (testare)

HEAD 4a33c02.

- Verifiering: web-bygget rc=0. ci-smoke rc=0 (PORT 18765, egen MariaDB) och testsviten 223 passed, körda på 54bf88e; `api/` och `scripts/` är oförändrade sedan dess.
- `.team/issue-19/prov/kor.sh`: 42 av 42 gröna (Chromium 28, sidor 11, WebKit 2, 35 s-fallet 1), 78 s utan bygge.
- Lyckade vägar: `.team/issue-15/prov/kor.sh http webb webkit` 58 kontroller, 0 röda (inloggning, utloggning, resor, mallar, inställningar, admin, export). För hand: inloggning med Enter, ändra och ta bort mall, spara inställningar med token, riktig Testa Force ("Force OK"), riktig dubblett i admin och riktig hastighetsgräns i klartext.
- Alla kriterier i ticketen uppfyllda, även Redigera utan svar.

Iakttagelser, låg:
1. Får spara eller ta bort under Redigera 502/504 säger webben `Kunde inte spara resan: HTTP 504`, fast ändringen kan ha gått igenom. Kriteriet gäller bara uteblivet svar.
2. Efter inloggning hamnar man på `/`, inte på sidan i `returnTo` (inte nytt).

## Godkänd (PO)

Alla kriterier visade på `4a33c02` (42 av 42, verifieringen grön). Iakttagelserna står i `docs/backlog/issue-19.md`.
