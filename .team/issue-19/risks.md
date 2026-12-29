# Risker issue-19 (grillning runda 1)

S = sannolikhet, K = konsekvens (L, M, H). H i K: fel eller saknad mätarställning i journalen.

## #19, webben

| Id | Risk | S | K | Hantering |
|---|---|---|---|---|
| R1 | Fälten töms inte efter start och avslut. Nästa start på samma sida har förra resans startvärde ifyllt: HA frågas inte, det gamla värdet sparas, och API:t kan skriva det som förra resans slut. Samma sak för slutfältet när nästa resa startats utanför sidan eller bilfiltret byts. Gör den nya spärren verkningslös. | H | H | Fråga F1. Test: två resor i följd utan omladdning |
| R2 | Utan HA-inställning svarar API:t 400 och `haCoversVehicle` är sann. Förare utan HA måste efter ändringen alltid fylla i värdet, och får ett engelskt fel. | M | M | Fråga F2. Test: inget HA inställt |
| R3 | Ingen väg att avsluta när mätaren inte går att läsa (föraren har lämnat bilen). En öppen resa spärrar nästa start för bilen. | M | M | Fråga F3 |
| R4 | Next-rewriten har normalt 30 s proxytimeout (ej uppmätt här). `force-update-and-poll` väntar minst 35 s. På LAN faller den då alltid, och felet är ett `500 Internal Server Error` i klartext, inte HA:s. | H | M | Arkitekt (A1). Prov med långsam väg genom byggd image |
| R5 | Svaret är inte JSON (Next 500, nginx 504 i HTML), `detail` är en lista (422) eller nätet är borta. Visas rått, som `[object Object]`, eller inte alls. | M | M | Test: ett fall per svarstyp. Reservtext med statuskod |
| R6 | `/trips/start` och `/trips/finish` saknar `catch`: vid nätfel händer ingenting synligt, föraren tror att det sparades. | M | H | Fråga F4. Test: avbruten begäran |
| R7 | Spärren går för långt: ifyllt värde, `0`, decimalkomma, HA som lyckas, eller den andra HA-vägen som lyckas efter att den första fallit, stoppas. | L | H | Test: positiva fall |
| R8 | Pågående resa som redan har sparat slutvärde (via Redigera) spärras fast värde finns. | L | L | Fråga F5 |
| R9 | Väntan kan bli flera minuter (två anrop). Värde som skrivs under väntan används inte. | M | L | Accepteras; knappen är spärrad |
| R10 | `12 345` tolkas som `12` (`parseFloat`). Finns redan, men ett ifyllt värde blir nu vanligare. | M | M | Förslag till PO: rätta om litet, annars backlogg |
| R11 | HA svarar med ett gammalt värde: resan sparas med 0 km. Täcks inte av #19. | H | H | Accepteras, utanför omfattningen; nämns i rapporten |
| R12 | Webben har inget testramverk: inget bestående skydd mot att spärren försvinner. | M | M | Accepteras; engångsprov. Inför inte testramverk i den här sprinten |

## #20 och #21 (om de tas med)

| Id | Risk | S | K | Hantering |
|---|---|---|---|---|
| R13 | Ny validering (#20) avvisar redigering av redan sparade rader (lärdom issue-18). | M | M | Test: spara orimligt värde före, läs, redigera, exportera |
| R14 | #20 ger 422 med lista, som webben visar fel (R5). | H | L | Gemensam feltolkning i #19 |
| R15 | Längdgräns (#21) spärrar redigering av befintlig lång text. | M | M | Bryt raden över sidor i stället för gräns |
| R16 | Radbrytning eller nytt typsnitt ändrar PDF:ens summor, sidbrytning eller image. Deklarationsunderlag. | M | H | Befintliga exporttester plus textuttag av summor före och efter; typsnittets licens |

## Hur #19 bevisas

Engångsprov `.team/issue-19/prov/`, byggt på `issue-15/prov/kor.sh` (byggd web och API, nät med aliaset `korjournal-api`, Playwright-container, namn `korjournal-issue19-*`). Tre lager:

1. **Chromium, HA-svaren styrda i webbläsaren** (`page.route` på `/api/integrations/**`, resorna går till riktigt API): start och avslut mot 502, 504, avbruten begäran och icke-JSON (R5); första vägen faller och andra lyckas, ifyllt `0` och komma (R7); inget HA (R2); två resor i följd (R1); avbruten `/trips/*` (R6). Sekunder per fall, ingen 35 s väntan.
2. **Riktig kedja, ett fall vid start och ett vid avslut:** `api/tests/fake_ha.py` i API-containerns nätrymd svarar 500. Visar att API:ts verkliga `detail` når dialogen. Ett långsamt fall (över 30 s) för R4.
3. **WebKit:** bara issue-exemplet (fel, ifyllt värde, rätt sträcka) och start.

Varje fall läser tillbaka resan via API:t (öppen respektive `distance_km`), inte bara skärmen. Provet körs först mot nuvarande webb och ska då vara rött. Mål under 3 minuter. Felvisningen på admin, mallar, inställningar och inloggning: ett fall per sida i lager 1.
