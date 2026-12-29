# 01: Start och avslut sparar inget utan mätarställning i tysthet

**What to build:** Start och avslut stoppar och ber om värdet när det varken är ifyllt eller går att hämta, fälten hör till en resa, och hämtningen hinner bli klar. Se specens Acceptanskriterier. Bygg avslut med HA-fel först.

**Blocked by:** None (can start immediately)

**Status:** klar

**Dokument:** README.md (Bilar utan Home Assistant), CHANGELOG.md (Unreleased)

- [x] Avslut och start med HA-fel: inget sparas, felet i klartext, ifyllt värde fungerar sedan (12,5 km).
- [x] Lyckad hämtning, andra vägen lyckas, annan bil: som specen.
- [x] Inte inställt: svensk text.
- [x] Sparat slutvärde används; utvägen via Redigera fungerar.
- [x] Två resor i följd, byte av resa, kortet för pågående resa.
- [x] `12 345` sparas som 12345.
- [x] Nätfel och svar som inte är JSON.
- [x] Hämtning på minst 35 s direkt mot webben lyckas.
- [x] Sidans övriga felbesked (redigera, ta bort, start, avslut) i klartext.
- [x] README och CHANGELOG.

## Acceptansprov (testare)

- Commit 0be8ceb, `.team/issue-19/prov/`. Kör: `.team/issue-19/prov/kor.sh [chromium] [webkit] [langsam]`; enskilda fall med `FALL=namn1,namn2`.
- Rött mot nuvarande webb: 21 fall, 5 gröna, 16 röda, 56 s utan bygge. Gröna redan nu och ska förbli det: `avslut_andra_vagen`, `start_andra_vagen`, `annan_bil`, `utvagen_redigera`, `mall_behaller_startvarde`.
- Går att få grönt: mot en tillfällig lösning (inte sparad) 20 av 21, där det sista var ett fel i provet som är rättat; fallet är sedan grönt för sig.
- Klar: alla 21 gröna. README och CHANGELOG provas inte här.
- Resultat (utvecklare): commit 6065e20, `.team/issue-19/prov/kor.sh` 21 av 21 gröna, 48 s utan bygge. Web-bygget i board.md gick igenom. api är orört.

## Test efter bygget (testare)

Kod c594088 (spec 970af53, prov 10df3f8).

- Verifiering: web-bygget rc=0, ci-smoke rc=0 (PORT 18765, egen MariaDB), testsviten 223 passed.
- `.team/issue-19/prov/kor.sh` på c594088: utvecklarens 21 fall 21 gröna. Med nya fall: 24 fall, 22 gröna, 2 röda, 55 s utan bygge.
- Uppfyllt: avslut och start med HA-fel, sedan ifyllt, lyckad hämtning, inte inställt, annan bil, utvägen, sparat slutvärde, två resor i följd, byte av resa, kortet, mellanslag, svar som inte är JSON, långsam hämtning, sidans felbesked. README och CHANGELOG lästa mot koden.
- **Inte uppfyllt** (tillkom i 970af53 efter bygget): Nätfel (`natfel_sparande`: texten säger "Resan är inte sparad") och Spärrat fält (`sparrat_falt`). CHANGELOG:s rad om misslyckat anrop behöver följa den nya texten.
- Bilbyte under väntan: sent HA-fel sparar inget och visas inte på fel kort (`sent_ha_svar_efter_bilbyte`, rött utan märkningen, provat). Byter man tillbaka före svaret visas det. Sparandet går till resan man tryckte på, med dess värde; den andra rörs inte (`byte_under_sparandet`).
- Utforskat utan anmärkning: HA "unavailable", mätarställning 0, dubbelklick på Starta, mobilbredd 390 px (beskedet i vy, fältet i fokus).

Iakttagelser, ingen är ny i denna ändring utom den första:
1. Har föraren bytt bil när ett fel kommer (hämtning eller sparande) visas det ingenstans. Resan är oförändrad.
2. Efter lyckat sparande med bytt bilfilter visar kortet "Starta ny resa" för en bil med pågående resa, tills filtret ändras (listan hämtas med det gamla filtret).
3. `12.345,6` sparas som 12,345 och `-5` godtas.
4. "Not authenticated" (utgången session) och "Trip already finished" visas på engelska.

## Varv 2 (utvecklare)

- Åtgärdat: beskedet försvinner inte när regnr ändras under väntan (samma resa: kortet, annan: ruta med regnr); startvärdet töms även efter lyckat avslut; fokus bara på samma resa; listan hämtas för aktuellt filter; osäkert sparande vid uteblivet svar och 5xx; spärrade mätarfält.
- Commit 95f98f3, `.team/issue-19/prov/kor.sh`: 29 av 29 gröna, 69 s utan bygge. Web-bygget i board.md gick igenom. api är orört.
- Dokument: CHANGELOG.md uppdaterad, README.md stämmer (ingen ändring).

## Test varv 2 (testare)

Kod 95f98f3 (HEAD fa8b40c).

- `kor.sh` alla delar: 29 av 29 gröna (Chromium 26, WebKit 2, 35 s-fallet 1), 68 s utan bygge. Web-bygget i board.md rc=0. api-jobbet inte omkört (api orört).
- De fem nya fallen i `prov.py` är genomlästa: väntade värden följer specen. `serverfel_sparande` täcker bara 500, `alert_vid_annan_resa` bara hämtningsfel; 504 och uteblivet svar efter byte är provade för hand.
- Nätfel/5xx, Spärrat fält, Byte under väntan: uppfyllda. Utforskat: sparfel (nätfel, 504) efter byte ger ruta med regnr vid avslut och start; byte och tillbaka ger beskedet på kortet; 429 säger inte "osäkert"; 500 efter att servern sparat ger "osäkert"; mobilbredd.

Iakttagelser:
1. Byter föraren sida (t.ex. till Mallar) under väntan och hämtningen sedan faller, sägs ingenting, varken där eller tillbaka på Resor. Inget sparas, resan är pågående.
2. Medan ett avslut eller en start pågår är även det andra kortets mätarfält spärrat, men dess knapp går att trycka på. Båda resorna sparades rätt i provet.
3. Tryck igen efter "osäkert" när resan var sparad ger "Trip already finished" (engelska, inte nytt).

## Varv 3 (utvecklare)

- Startfältet töms efter varje lyckat avslut. Ett fel som kommer efter sidbyte visas i en ruta. Nya fall: `tappat_startsvar_bilbyte`, `fel_efter_sidbyte`.
- Commit 7fdd1b9, `.team/issue-19/prov/kor.sh`: 31 av 31 gröna, 80 s utan bygge. Web-bygget i board.md gick igenom. api är orört.
- Dokument: CHANGELOG.md (sidbyte), README.md oförändrad.

## Test varv 3 (testare)

HEAD 5c953c2. Web-bygget rc=0. `kor.sh` alla delar: 31 av 31 gröna (Chromium 28, WebKit 2, 35 s-fallet 1), 78 s utan bygge. api inte omkört (api orört). De två nya fallen är röda mot webben före varv 3 (9331e38), alltså prövar de rättningen. Iakttagelse 1 från varv 2 (tyst efter sidbyte) är rättad.

Kvar att veta, låg: ett avslut tömmer nu även ett startvärde som skrivits för en annan bil innan föraren bytte till den resa som avslutas. Fältet syns tomt, inget fel värde sparas.


## Godkänd (PO)

Alla kriterier visade på `5c953c2` (testarens 31 av 31, web-bygget grönt, granskaren utan STOPP). Dokumenten stämmer med det föraren märker. Varv 3:s rättning av tystnaden vid sidbyte bekräftad.
